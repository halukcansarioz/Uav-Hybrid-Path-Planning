"""PSO ve L-BFGS-B iterasyonlarını adım adım açıklayıp tablo/grafik üretir.

Çalıştırma (proje kök klasöründen):
    python Kod/experiments/iterasyon_goster.py          # seçilmiş iterasyonlar
    python Kod/experiments/iterasyon_goster.py --hepsi  # bütün kabul edilmiş iterasyonlar

PSO iterasyonu, sürüdeki bütün parçacıkların bir tur güncellenmesidir.
L-BFGS-B iterasyonu ise 54 boyutlu kontrol noktası vektörünün bir kabul edilmiş
çözücü adımıdır. İki yöntemdeki iterasyon sayıları aynı işi ifade etmez.

Grafik: Kod/results/iterasyon/iterasyonlar.png
Not: Gerçek L-BFGS-B nit değeri SciPy/BLAS sürümüne ve sayısal ortama göre
değişebilir. maxiter üst sınırdır; çözücü daha erken yakınsayabilir.
"""
import os
import sys

import numpy as np
from scipy.optimize import minimize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import iha_hibrit_rota_planlama as sim  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

SEED = 42
N_PARCACIK, N_WP, N_ITER, N_CTRL = 60, 6, 120, 20


def baslik(metin):
    print("\n" + "=" * 72 + f"\n{metin}\n" + "=" * 72)


# GÖREV: PSO'nun başlangıç popülasyonunu aynı seed ile yeniden kurar ve ilk turdaki
# tek koordinat güncellemesini denklemdeki üç bileşene ayırarak gösterir.
def pso_tek_adim():
    baslik("AŞAMA 1: PSO, ilk iterasyon (3. parçacık, 3. ara nokta, y koordinatı)")
    np.random.seed(SEED)
    dim = N_WP * 3
    alt = np.tile([4.0, 4.0, sim.Z_MIN], N_WP)
    ust = np.tile([96.0, 96.0, sim.Z_MAX], N_WP)
    duz = np.linspace(sim.BASLANGIC, sim.HEDEF, N_WP + 2)[1:-1].flatten()
    X = np.array([np.clip(duz + np.random.normal(0.0, 20.0, size=dim), alt, ust)
                  for _ in range(N_PARCACIK)])
    V = np.random.uniform(-4.0, 4.0, size=(N_PARCACIK, dim))
    maliyet = np.array([sim.pso_maliyet(x, N_WP) for x in X])
    g_best = X[np.argmin(maliyet)]
    r1 = np.random.rand(N_PARCACIK, dim)
    r2 = np.random.rand(N_PARCACIK, dim)

    # Vektörde her waypoint sırası [x, y, z] biçimindedir.
    # j=7, üçüncü ara noktanın y koordinatıdır; i=2 ise üçüncü parçacıktır.
    i, j = 2, 7
    w, c1, c2 = 0.9, 1.7, 1.7
    x, v, p, g = X[i, j], V[i, j], X[i, j], g_best[j]
    # İlk turda kişisel en iyi konum başlangıç konumuna eşittir (p_best = x);
    # dolayısıyla ilk bilişsel bileşen sıfır olur. Sonraki turlarda sıfır olmayabilir.
    atalet = w * v
    bilissel = c1 * r1[i, j] * (p - x)
    sosyal = c2 * r2[i, j] * (g - x)
    v_yeni = np.clip(atalet + bilissel + sosyal, -8.0, 8.0)
    x_yeni = np.clip(x + v_yeni, alt[j], ust[j])

    print(f"konum x = {x:.2f} m   hız v = {v:.2f}   p_best = {p:.2f} m   g_best = {g:.2f} m")
    print(f"r1 = {r1[i, j]:.3f}   r2 = {r2[i, j]:.3f}   w = {w}   c1 = c2 = {c1}")
    print(f"atalet   = w*v               = {atalet:6.2f}")
    print(f"bilişsel = c1*r1*(p_best - x) = {bilissel:6.2f}")
    print(f"sosyal   = c2*r2*(g_best - x) = {sosyal:6.2f}")
    print(f"yeni hız   = {v_yeni:.2f}")
    print(f"yeni konum = {x:.2f} + ({v_yeni:.2f}) = {x_yeni:.2f} m")


# GÖREV: Projedeki PSO'yu aynı seed ile çalıştırır ve en iyi maliyetin tur boyunca
# değişimini gösterir. t=0 başlangıç popülasyonudur; t=120 son güncellemenin sonucudur.
def pso_tablosu(hepsi):
    baslik(f"AŞAMA 1: PSO, {N_ITER} iterasyon ({N_PARCACIK} parçacık)")
    np.random.seed(SEED)
    wps, gecmis, _ = sim.pso_calistir(n_wp=N_WP, n_parcacik=N_PARCACIK, n_iter=N_ITER)
    print(f"{'t':>4} {'atalet w':>10} {'en iyi maliyet':>16}")
    # Varsayılan çıktı okunabilirlik için seçilmiş turları gösterir.
    # --hepsi seçeneği başlangıç durumunu ve 120 güncellemenin tamamını listeler.
    secilen = range(N_ITER + 1) if hepsi else [0, 1, 5, 10, 20, 40, 80, 120]
    for t in secilen:
        w = "-" if t == 0 else f"{0.9 - 0.5 * (t - 1) / (N_ITER - 1):.3f}"
        print(f"{t:>4} {w:>10} {gecmis[t]:>16.2f}")
    return wps


# GÖREV: PSO taslağını 20 kontrol noktalı B-spline'a aktarır ve L-BFGS-B'yi çalıştırır.
# callback yalnızca çözücünün kabul ettiği iterasyon noktalarını saklar; çizgi araması
# sırasında denenip reddedilen ara noktalar ayrı iterasyon olarak sayılmaz.
def lbfgs_calistir(wps):
    Q0 = sim.cokgen_ornekle(wps, n_ornek=N_CTRL)
    B, d1B, d2B, d3B = sim.bspline_matrisleri_olustur(N_CTRL, derece=3, n_ornek=150)

    def fn(x):
        return sim.amac_ve_analitik_gradyan(x, B, d1B, d2B, d3B, 28.0)

    x0 = Q0[1:-1].flatten()
    adimlar = [x0.copy()]
    sinir = list(zip(np.tile([2.0, 2.0, sim.Z_MIN], N_CTRL - 2),
                     np.tile([98.0, 98.0, sim.Z_MAX], N_CTRL - 2)))
    # Ayarlar ana uygulamadaki SciPy L-BFGS-B ayarlarıyla aynıdır.
    # jac=True: amaç fonksiyonu analitik gradyanı da döndürür.
    # maxiter üst sınırdır; ftol ve gtol sağlanırsa çözücü daha önce durabilir.
    sonuc = minimize(
        fn, x0, method="L-BFGS-B", jac=True, bounds=sinir,
        callback=lambda xk: adimlar.append(xk.copy()),
        options={"maxiter": 2000, "ftol": 1e-9, "gtol": 1e-5, "maxcor": 10},
    )
    if len(adimlar) != sonuc.nit + 1:
        raise RuntimeError(
            "Kaydedilen kabul edilmiş iterasyonlar ile SciPy nit alanı uyuşmuyor: "
            f"{len(adimlar) - 1} callback / {sonuc.nit} nit."
        )

    def Q_yap(x):
        return np.vstack([sim.BASLANGIC, x.reshape(-1, 3), sim.HEDEF])

    return fn, adimlar, Q_yap, B, sonuc


# GÖREV: İlk kabul edilmiş L-BFGS-B adımında bir kontrol noktasının değişimini gösterir.
# Bu örnek, PSO'daki bir parçacık adımı değil; 54 değişkenli eğri optimizasyonunun
# tek bir kabul edilmiş parametre güncellemesidir.
def lbfgs_tek_adim(fn, adimlar, Q_yap):
    baslik("AŞAMA 2: L-BFGS-B, ilk iterasyon (Q2 kontrol noktası)")
    if len(adimlar) < 2:
        print("L-BFGS-B ilk iterasyon üretmeden durdu; tek-adım örneği gösterilemiyor.")
        return
    _, grad = fn(adimlar[0])
    once, sonra = Q_yap(adimlar[0])[2], Q_yap(adimlar[1])[2]
    g = grad.reshape(-1, 3)[1]
    print(f"önce   (k=0): x = {once[0]:6.2f}  y = {once[1]:6.2f}  z = {once[2]:6.2f}")
    print(f"gradyan     : x = {g[0]:8.0f}  y = {g[1]:8.0f}  z = {g[2]:8.0f}")
    print(f"sonra  (k=1): x = {sonra[0]:6.2f}  y = {sonra[1]:6.2f}  z = {sonra[2]:6.2f}")


# GÖREV: Her kabul edilmiş iterasyon için amaç fonksiyonu, rota uzunluğu ve
# minimum engel açıklığını gösterir. Açıklık sütunu güvenlik kararını görmeyi sağlar;
# amaç fonksiyonunun azalması tek başına güvenli rota garantisi değildir.
def lbfgs_tablosu(fn, adimlar, Q_yap, B, sonuc, hepsi):
    son = len(adimlar) - 1
    baslik(
        f"AŞAMA 2: L-BFGS-B, nit={sonuc.nit}, nfev={sonuc.nfev}, "
        f"status={sonuc.status}, success={sonuc.success}"
    )
    print("Not: k kabul edilmiş parametre güncellemesini gösterir; nfev fonksiyon/gradyan değerlendirmeleridir.")
    print(f"{'k':>5} {'maliyet J':>12} {'uzunluk (m)':>12} {'açıklık (m)':>12}  >= 3 m?")
    if hepsi:
        secilen = range(son + 1)
    else:
        secilen = sorted({k for k in [0, 1, 5, 10, 50, 100, 500] if k < son} | {son})
    for k in secilen:
        Q = Q_yap(adimlar[k])
        J, _ = fn(adimlar[k])
        uzunluk = np.sum(np.linalg.norm(np.diff(B @ Q, axis=0), axis=1))
        d = sim.guvenlik_kabul_kontrolu(Q, bspline=True)["min_aciklik_m"]
        print(f"{k:>5} {J:>12.2f} {uzunluk:>12.2f} {d:>12.3f}  {'Evet' if d >= 3 else 'Hayır'}")


# GÖREV: Rapordaki şekli çizer: solda rotanın değişimi, sağda maliyetin azalışı.
def grafik_ciz(fn, adimlar, Q_yap, B):
    son = len(adimlar) - 1
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.6))
    for cx, cy, r, _ in sim.ENGELLER:
        a.add_patch(plt.Circle((cx, cy), r, color="#94a3b8", alpha=0.4))
    stiller = [(0, "#f59e0b", "--"), (5, "#a855f7", "-."), (50, "#2563eb", ":"), (son, "#10b981", "-")]
    for k, renk, stil in stiller:
        if k <= son:
            P = B @ Q_yap(adimlar[k])
            a.plot(P[:, 0], P[:, 1], color=renk, linestyle=stil, linewidth=2, label=f"k = {k}")
    a.set(title="(a) Rotanın L-BFGS-B iterasyonlarındaki hali", xlabel="X (m)", ylabel="Y (m)",
          xlim=(0, 100), ylim=(0, 100), aspect="equal")
    a.legend(loc="lower right")
    b.semilogy([fn(x)[0] for x in adimlar], color="#10b981", linewidth=2)
    b.set(title="(b) Amaç fonksiyonunun azalışı", xlabel="İterasyon k", ylabel="J(Q_k)  (log ölçek)")
    b.grid(alpha=0.3)
    fig.tight_layout()
    klasor = os.path.join(ROOT, "results", "iterasyon")
    os.makedirs(klasor, exist_ok=True)
    yol = os.path.join(klasor, "iterasyonlar.png")
    fig.savefig(yol, dpi=150)
    plt.close(fig)
    print(f"\nGrafik kaydedildi: {yol}")


def main():
    hepsi = "--hepsi" in sys.argv
    pso_tek_adim()
    wps = pso_tablosu(hepsi)
    fn, adimlar, Q_yap, B, sonuc = lbfgs_calistir(wps)
    lbfgs_tek_adim(fn, adimlar, Q_yap)
    lbfgs_tablosu(fn, adimlar, Q_yap, B, sonuc, hepsi)
    grafik_ciz(fn, adimlar, Q_yap, B)


if __name__ == "__main__":
    main()
