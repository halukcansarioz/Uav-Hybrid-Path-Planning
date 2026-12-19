# Proje Açıklama Rehberi: Problem, Formüller ve Grafikler

Bu dosya projeyi baştan sona, sade bir dille anlatır: problem ne, nasıl çözülüyor, her formüldeki her harf ne demek, rapordaki, sunumdaki ve uygulamadaki her grafik ne gösteriyor.

**İçindekiler**

1. [Problem](#1-problem)
2. [Çözüm fikri](#2-çözüm-fikri)
3. [Formüller ve değişkenler](#3-formüller-ve-değişkenler)
4. [Rapordaki grafikler](#4-rapordaki-grafikler)
5. [Sunumdaki grafikler, slayt slayt](#5-sunumdaki-grafikler-slayt-slayt)
6. [Uygulamadaki grafikler](#6-uygulamadaki-grafikler)
7. [Kısa sözlük](#7-kısa-sözlük)
8. [Hocanın sorabileceği sorular](#8-hocanın-sorabileceği-sorular)

---

## 1. Problem

### 1.1 Tek cümleyle

> Bir İHA'yı A noktasından B noktasına, **hiçbir engele 3 metreden fazla yaklaşmadan**, **kısa** ve **keskin dönüşü olmayan** bir rotayla götürmek istiyoruz. Bu rotayı bilgisayar nasıl bulur?

### 1.2 Verilenler

| Ne | Değer |
|---|---|
| Uçuş sahası | 100 m × 100 m × 50 m |
| Kalkış noktası | (x, y, z) = (5, 5, 8) m |
| Hedef noktası | (x, y, z) = (95, 95, 32) m |
| Engeller | 8 silindir (bina gibi), yarıçap 8–11 m, yükseklik 35–48 m |
| Güvenlik şartı | Rotanın her noktası engellere en az 3 m uzakta |
| İrtifa sınırı | 3 m ≤ z ≤ 48 m |

### 1.3 İstenen

Aynı anda dört şey:

1. **Güvenli olsun**: engele çarpmasın, 3 m payı korusun.
2. **Kısa olsun**: gereksiz dolanmasın.
3. **Pürüzsüz olsun**: ani hızlanma ve sarsıntı gerektirecek kıvrımlar olmasın.
4. **Dönüşleri yumuşak olsun**: keskin köşe olmasın.

Bu hedefler birbiriyle çelişir. En kısa yol engellerin içinden geçer. En güvenli yol çok dolanır. Bu yüzden problem bir **optimizasyon** problemidir: dört hedefi tek bir "maliyet" sayısında toplarız ve bu sayıyı en küçük yapan rotayı ararız.

### 1.4 Optimizasyon problemi olarak

- **Karar değişkenleri (neyi değiştiriyoruz?)**: Rotanın şeklini belirleyen 20 kontrol noktası. İlk ve son nokta (kalkış, hedef) sabittir. Kalan 18 noktanın x, y, z değerleri, yani **18 × 3 = 54 sayı** aranır.
- **Amaç fonksiyonu (neyi en küçük yapıyoruz?)**: J = uzunluk + pürüzsüzlük + engel cezası + eğrilik.
- **Kısıtlar**: Noktalar saha ve irtifa sınırları içinde kalır. Engel şartı amaç fonksiyonuna ceza olarak eklenir ve sonuçta ayrıca 10.000 noktada kontrol edilir.

### 1.5 Neden zor?

Maliyet fonksiyonu **konveks değildir**: birçok çukuru (yerel minimum) vardır. Sisli bir dağda en alçak noktayı aramaya benzer. Sadece "aşağı doğru yürürsen" ilk rastladığın çukurda kalırsın, o çukur en alçak yer olmayabilir.

- **Sadece gradyan** kullanırsak: düz çizgiden başlar, yanlış çukura düşer. Bizim deneyde rota engelin içinden geçti (açıklık −0,58 m).
- **Sadece PSO** kullanırsak: engellerin etrafından bir yol bulur, ama rota doğru parçalarından oluşur ve 41° köşeleri vardır.

## 2. Çözüm fikri

İki yöntemi art arda kullanıyoruz:

1. **Aşama 1, PSO (kaba arama):** 60 aday rota, 120 tur boyunca birbirinden öğrenerek engellerin etrafından geçen bir taslak bulur. Türev kullanmaz. *"Hangi vadiden gideceğiz?"* sorusunu çözer.
2. **Ara adım, B-spline:** Köşeli taslağın üzerine 20 kontrol noktası konur ve bunlardan yumuşak bir eğri üretilir.
3. **Aşama 2, L-BFGS-B (ince ayar):** Gradyana (türeve) bakarak 54 sayıyı adım adım oynatır ve maliyeti düşürür. *"Bu vadiden en güzel nasıl geçeriz?"* sorusunu çözer.
4. **Kontrol:** Çıkan eğri 10.000 noktada ölçülür. Her yerde en az 3 m açıklık varsa kabul edilir.

PSO ve GA burada **eğitilen bir model değildir**. Veri seti ya da öğrenme aşaması yoktur; bunlar meta-sezgisel arama algoritmalarıdır.

---

## 3. Formüller ve değişkenler

Denklem numaraları rapordakilerle aynıdır.

### 3.1 İHA hareket denklemi (1)

$$m\,\ddot p = -m g e_3 + T R e_3 - f_{drag}, \qquad I\dot\omega + \omega\times(I\omega) = \tau$$

| Sembol | Ne demek | Birim |
|---|---|---|
| $m$ | İHA'nın kütlesi | kg |
| $p$ | İHA'nın konumu (x, y, z) | m |
| $\ddot p$ | İvme (konumun zamana göre 2. türevi) | m/s² |
| $g$ | Yerçekimi ivmesi, 9,81 | m/s² |
| $e_3$ | Yukarıyı gösteren birim vektör (0, 0, 1) | — |
| $T$ | Pervanelerin toplam itkisi | N |
| $R$ | İHA'nın duruşunu veren dönme matrisi (3×3) | — |
| $f_{drag}$ | Hava direnci kuvveti | N |
| $I$ | Atalet tensörü: dönmeye karşı direnç | kg·m² |
| $\omega,\ \dot\omega$ | Açısal hız ve açısal ivme | rad/s, rad/s² |
| $\tau$ | Motorların ürettiği moment (tork) | N·m |

**Anlamı:** İlk denklem "kuvvet = kütle × ivme", ikincisi bunun dönme hali. Simülasyonda çözülmez; rotanın neden pürüzsüz olması gerektiğini açıklamak için vardır.

### 3.2 Eğri parametresi, türevler ve geometrik eğrilik (2), (3), (4)

Koddaki B-spline eğrisi gerçek zamanla değil, normalize edilmiş $u\in[0,1]$ parametresiyle örneklenir:

$P(u)=B(u)Q,\quad P_u=\frac{dP}{du},\quad P_{uu}=\frac{d^2P}{du^2},\quad P_{uuu}=\frac{d^3P}{du^3}$

Geometrik eğrilik, düzenli bir eğri parametrelemesi için şu şekilde hesaplanır:

$\kappa(u)=\frac{\lVert P_u(u)\times P_{uu}(u)\rVert}{\lVert P_u(u)\rVert^3}$

| Sembol | Ne demek |
|---|---|
| $u$ | 0 ile 1 arasındaki normalize eğri parametresi; fiziksel zaman değildir |
| $P(u)$ | Eğri üzerindeki konum vektörü |
| $P_u$ | Eğrinin $u$ parametresine göre birinci türevi; kod değişkeni V |
| $P_{uu}$ | $u$ parametresine göre ikinci türev; kod değişkeni A |
| $P_{uuu}$ | $u$ parametresine göre üçüncü türev; kod değişkeni J |
| $\kappa$ | Geometrik eğrilik. Dönüş yarıçapı $=1/\kappa$ |
| $\times$ | Vektörel çarpım |
| $\lVert\cdot\rVert$ | Vektörün uzunluğu |
| $z_{min}, z_{max}$ | Kontrol noktalarına uygulanan irtifa sınırları (3 m, 48 m) |

**Önemli uygulama ayrımı:** bspline_matrisleri_olustur fonksiyonu $u$ değerlerini np.linspace(0, 1, n_ornek) ile üretir ve SciPy B-spline türevlerini bu parametreye göre alır. Dolayısıyla kodda V, A ve J adlarıyla tutulan diziler fiziksel hız (m/s), ivme (m/s²) ve jerk (m/s³) değildir; sırasıyla $dP/du$, $d^2P/du^2$ ve $d^3P/du^3$ değerleridir. Eğrilik bu türevlerden geometrik olarak hesaplanabilir; ancak fiziksel hız/ivme/jerk limitleri için ayrıca zaman parametreleştirmesi ve araç dinamiği modeli gerekir. Bu proje kodu böyle bir zaman yasası oluşturmaz ve bu dinamik limitleri sert kısıt olarak uygulamaz.

### 3.3 Engele uzaklık (5), (6)

$$d_{xy,k}(p)=\sqrt{(x-c_{x,k})^2+(y-c_{y,k})^2}-r_k$$

$$d_k(p)=\begin{cases} d_{xy,k}(p) & z\le h_k\\ \sqrt{\max(d_{xy,k}(p),0)^2+(z-h_k)^2} & z>h_k\end{cases}$$

| Sembol | Ne demek |
|---|---|
| $k$ | Engelin numarası (1'den 8'e) |
| $x, y, z$ | Ölçtüğümüz noktanın koordinatları |
| $c_{x,k}, c_{y,k}$ | k. silindirin merkezi |
| $r_k$ | k. silindirin yarıçapı |
| $h_k$ | k. silindirin yüksekliği |
| $d_{xy,k}$ | Noktanın silindire yatay uzaklığı. Negatifse nokta silindirin hizasının içinde |
| $d_k$ | Noktanın k. engele 3B uzaklığı |
| $d(p)=\min_k d_k(p)$ | Noktanın **en yakın** engele uzaklığı (açıklık) |

**Anlamı:** Silindirden alçaktaysan yalnızca yatay uzaklığa bakılır. Silindirden yüksekteysen üst kenara olan çapraz uzaklığa bakılır.

### 3.4 Engel cezası (7)

$$\phi_{obs}(p)=\left[\frac{1}{k_s}\ln\!\left(1+e^{k_s\,(d_{güv,etkin}-d(p))}\right)\right]^2$$

| Sembol | Ne demek | Değer |
|---|---|---|
| $\phi_{obs}$ | O noktanın engel cezası | hesaplanır |
| $d(p)$ | Noktanın en yakın engele uzaklığı | hesaplanır |
| $d_{güv}$ | İstenen güvenlik payı | 3,0 m |
| $d_{güv,etkin}$ | Optimizasyonda hedeflenen pay. Eğri köşeleri biraz kestiği için 0,72 m fazlası alınır | 3,72 m |
| $k_s$ | Cezanın ne kadar keskin başladığı | 3,5 |
| $\ln, e$ | Doğal logaritma ve üstel fonksiyon. İkisi birlikte "softplus" denen yumuşak rampayı yapar | — |

**Anlamı:** Engelden uzaksan ceza neredeyse 0. 3,72 m'ye yaklaştıkça yumuşakça başlar, içeri girdikçe karesiyle büyür.

### 3.5 Amaç fonksiyonu (8): projenin ana formülü

$$\min_Q\; J(Q)= J_{uzunluk}+J_{pürüzsüzlük}+J_{engel}+J_{eğrilik}$$

$$J_{uzunluk}=\sum_{i=1}^{N-1}\lVert p_{i+1}-p_i\rVert$$

$$J_{pürüzsüzlük}=\frac1N\sum_{i=1}^{N}\left(\alpha_a\lVert a_i\rVert^2+\alpha_j\lVert j_i\rVert^2\right)$$

$$J_{engel}=w_{obs}\sum_{i=1}^{N}\phi_{obs}(p_i),\qquad J_{eğrilik}=\frac{w_\kappa}{N}\sum_{i=1}^{N}\kappa_i^2$$

| Sembol | Ne demek | Koddaki değer |
|---|---|---|
| $J$ | Toplam maliyet. Küçük olması iyi | — |
| $Q$ | Kontrol noktaları (20 nokta × 3 koordinat). Aradığımız şey | — |
| $\min_Q$ | "J'yi en küçük yapan Q'yu bul" | — |
| $N$ | Eğri üzerinde ölçüm yapılan nokta sayısı | 150 |
| $i$ | Ölçüm noktasının sıra numarası | 1…150 |
| $p_i$ | Eğrinin i. noktasının konumu | — |
| $a_i, j_i$ | O noktada eğrinin 2. ve 3. türevi (ivme ve jerk göstergesi; parametreye göre, gerçek zamana göre değil) | — |
| $\kappa_i$ | O noktadaki eğrilik | — |
| $\alpha_a$ | İvme cezasının ağırlığı | 0,015 |
| $\alpha_j$ | Jerk cezasının ağırlığı | 0,00022 |
| $w_{obs}$ | Engel cezasının ağırlığı | 28 |
| $w_\kappa$ | Eğrilik cezasının ağırlığı | 55 |
| $\sum$ | Toplama işareti | — |

**Ağırlık ne işe yarar?** Hangi hedefin ne kadar önemli olduğunu söyler. $w_{obs}$ büyürse rota engellerden daha çok kaçar ama uzayabilir.

### 3.6 Gradyan (9), (10), (10a)–(10d)

Gradyan şu soruyu cevaplar: **"Bu kontrol noktasını biraz oynatırsam maliyet ne kadar değişir?"**

$$\nabla_Q J_{pürüzsüzlük}=\frac2N\left(\alpha_a B''^{T}B''+\alpha_j B'''^{T}B'''\right)Q \tag{9}$$

$$\frac{\partial\phi_{obs}}{\partial p_i}=-2\,\text{softplus}_{k_s}(s_i)\,\sigma(k_s s_i)\,\nabla_p d(p_i) \tag{10}$$

$$\nabla_Q J = B^T(G_{len}+G_{obs})+\nabla_Q J_{pürüzsüzlük}+B'^{T}G_{V,\kappa}+B''^{T}G_{A,\kappa} \tag{10d}$$

| Sembol | Ne demek |
|---|---|
| $\nabla_Q$ | Q'ya göre gradyan (tüm kısmi türevlerin listesi) |
| $\partial$ | Kısmi türev |
| $B$ | Kontrol noktalarından eğri noktalarını üreten matris: $P=BQ$ |
| $B', B'', B'''$ | B-spline baz fonksiyonlarının $u$ parametresine göre 1., 2. ve 3. türevleri; fiziksel zaman türevleri değildir |
| $^T$ | Matrisin devriği (transpozu) |
| $s_i = d_{güv,etkin}-d(p_i)$ | i. noktanın ihlal miktarı. Pozitifse fazla yakın |
| $\text{softplus}_{k_s}(s)$ | $\frac{1}{k_s}\ln(1+e^{k_s s})$, yumuşak rampa |
| $\sigma$ | Sigmoid, $1/(1+e^{-x})$. Softplus'ın türevi |
| $\nabla_p d(p_i)$ | Engelden en hızlı uzaklaşma yönü |
| $G_{len}$ | Uzunluk teriminin her eğri noktasına göre türevi (10a) |
| $G_{obs}$ | Engel teriminin her eğri noktasına göre türevi |
| $G_{V,\kappa}, G_{A,\kappa}$ | Eğrilik teriminin hıza ve ivmeye göre türevleri (10b, 10c) |

(10a)–(10c) içindeki ek semboller: $g_{seg,i}$ i. parçanın birim yön vektörü; $V_i, A_i$ i. noktadaki 1. ve 2. türev; $C_i=V_i\times A_i$; $L_\kappa$ eğrilik maliyeti; $\varepsilon,\varepsilon_0$ sıfıra bölmeyi önleyen çok küçük sayılar ($10^{-12}$, $10^{-4}$).

### 3.7 PSO (11), (12), (13)

$$x_i=[x_{i,1},y_{i,1},z_{i,1},\dots,x_{i,6},y_{i,6},z_{i,6}]^T$$

$$v_i^{t+1}=w^t v_i^t+c_1r_1\,(p_{best,i}-x_i^t)+c_2r_2\,(g_{best}-x_i^t)$$

$$x_i^{t+1}=x_i^t+v_i^{t+1},\qquad w^t=0{,}9-0{,}5\frac{t}{T-1}$$

| Sembol | Ne demek | Değer |
|---|---|---|
| $i$ | Parçacık (aday rota) numarası | 1…60 |
| $t$ | Tur (iterasyon) numarası | 0…119 |
| $T$ | Toplam tur sayısı | 120 |
| $x_i^t$ | i. parçacığın konumu = o rotanın 6 ara noktası, 18 sayı | — |
| $v_i^t$ | Parçacığın hızı = bu turda sayıların ne kadar değişeceği. **İHA'nın hızı değildir** | en çok ±8 |
| $p_{best,i}$ | Bu parçacığın şimdiye kadar bulduğu en iyi rota | — |
| $g_{best}$ | Bütün sürünün bulduğu en iyi rota | — |
| $w^t$ | Atalet: eski hızın ne kadarı korunacak | 0,9 → 0,4 |
| $c_1$ | Kendi rekoruna çekim gücü (bilişsel) | 1,7 |
| $c_2$ | Sürünün rekoruna çekim gücü (sosyal) | 1,7 |
| $r_1, r_2$ | Her turda yeniden üretilen rastgele sayılar | 0 ile 1 arası |

PSO'nun kendi maliyeti daha basittir: **uzunluk + 280 × Σ(ihlal²) + 22 × (ihlalli nokta sayısı) + 10 × Σ(1 − cos α)**. Burada *ihlal*, noktanın 3 m sınırından ne kadar içeri girdiği; *α*, ardışık iki doğru parçasının yönleri arasındaki açıdır.

### 3.8 KKT koşulları (14)

$$\nabla_x L(x^*,\mu^*)=0,\qquad \mu_i^*\ge0,\qquad g_i(x^*)\le0,\qquad \mu_i^* g_i(x^*)=0$$

| Sembol | Ne demek |
|---|---|
| $x^*$ | En iyi çözüm |
| $f(x)$ | En küçük yapılacak fonksiyon |
| $g_i(x)\le0$ | i. eşitsizlik kısıtı (ör. $z-48\le0$) |
| $\mu_i^*$ | Lagrange çarpanı: o kısıtın çözümü ne kadar "ittiği" |
| $L = f+\sum_i\mu_i g_i$ | Lagrangian |

**Anlamı:** En iyi noktada ya gradyan sıfırdır ya da bir sınıra dayanmışsındır ve sınır seni geri itiyordur.

### 3.9 L-BFGS-B (15) ve Wolfe koşulları

$$d_k=-H_k\nabla f(x_k),\qquad x_{k+1}=x_k+\alpha_k d_k$$

$$s_k=x_{k+1}-x_k,\qquad y_k=\nabla f(x_{k+1})-\nabla f(x_k),\qquad \rho_k=\frac1{y_k^Ts_k}$$

$$H_{k+1}=(I-\rho_ks_ky_k^T)\,H_k\,(I-\rho_ky_ks_k^T)+\rho_ks_ks_k^T$$

$$f(x_k+\alpha_kd_k)\le f(x_k)+c_1\alpha_k\nabla f(x_k)^Td_k$$

$$|\nabla f(x_k+\alpha_kd_k)^Td_k|\le c_2|\nabla f(x_k)^Td_k|$$

| Sembol | Ne demek |
|---|---|
| $k$ | İterasyon (adım) numarası |
| $x_k$ (ya da $Q_k$) | k. adımdaki kontrol noktaları |
| $\nabla f(x_k)$ (ya da $\nabla J(Q_k)$) | O andaki gradyan |
| $d_k$ | Arama yönü: hangi yöne gideceğiz |
| $\alpha_k$ | Adım boyu: o yönde ne kadar gideceğiz |
| $H_k$ | Ters Hessian yaklaşımı: eğrilik bilgisiyle yönü düzelten matris |
| $s_k$ | Son adımda konum ne kadar değişti |
| $y_k$ | Son adımda gradyan ne kadar değişti |
| $\rho_k$ | Güncellemede kullanılan ölçek sayısı |
| $I$ | Birim matris |
| $m$ | Hafızada tutulan son $(s,y)$ çifti sayısı ("L" = limited memory) |
| $n$ | Değişken sayısı (54) |
| $c_1, c_2$ | Wolfe sabitleri, $0<c_1<c_2<1$. **PSO'daki $c_1,c_2$ ile ilgisi yoktur** |
| "B" | Box: her değişkenin alt ve üst sınırı var |

**Anlamı:** 1. Wolfe koşulu "adım maliyeti yeterince düşürsün", 2. Wolfe koşulu "adım gereğinden kısa kalmasın" der.

### 3.10 B-spline eğrisi (16)

$$p(u)=\sum_{j=0}^{M-1}N_{j,p}(u)\,Q_j,\qquad u\in[0,1]$$

| Sembol | Ne demek | Değer |
|---|---|---|
| $p(u)$ | Eğri üzerindeki nokta | — |
| $u$ | Rotanın neresinde olduğumuz: 0 kalkış, 1 hedef | 0…1 |
| $M$ | Kontrol noktası sayısı | 20 |
| $j$ | Kontrol noktasının numarası (burada jerk değil) | 0…19 |
| $Q_j$ | j. kontrol noktası | — |
| $N_{j,p}(u)$ | Temel fonksiyon: j. noktanın eğriyi u'da ne kadar çektiği | — |
| alt indis $p$ | Eğrinin derecesi (kübik) | 3 |
| $U$ | Düğüm vektörü: eğri parçalarının birleştiği u değerleri | — |

### 3.11 Enerji modeli

$$E=P_0\,t+\frac{m g\,\Delta h^+}{\eta}+\sum\frac{\Delta(\tfrac12mv^2)^+}{\eta}$$

| Sembol | Ne demek | Değer |
|---|---|---|
| $E$ | Tahmini toplam enerji | J |
| $P_0$ | Havada kalma ve seyir gücü | 180 W |
| $t$ | Uçuş süresi | s |
| $m$ | Kütle | 1,5 kg |
| $g$ | Yerçekimi | 9,81 m/s² |
| $\Delta h^+$ | Toplam tırmanılan yükseklik (inişler sayılmaz) | m |
| $\eta$ | Motor + pervane verimi | 0,70 |
| $v$ | Uçuş hızı (seyirde 10 m/s, virajda $\sqrt{a_{max}/\kappa}$ ile sınırlı) | m/s |
| $a_{max}$ | İvme sınırı | 4 m/s² |
| $\Delta(\cdot)^+$ | Yalnızca artışlar (yeniden hızlanmalar) sayılır | — |

### 3.11.1 Rüzgâr farkındalıklı segment uçuş süresi

Her rota segmentinde hava hızı $V_a$ sabit, rüzgâr $W_i$ ise segment orta irtifasında sabit kabul edilir. $\Delta p_i$ segment yer değiştirmesi olmak üzere:

$
q_i=W_i^\top\Delta p_i,\quad
K_i=(V_a-\lVert W_i\rVert)(V_a+\lVert W_i\rVert),\quad
S_i=\sqrt{q_i^2+K_i\lVert\Delta p_i\rVert^2}
$

$
t_i=
\begin{cases}
\dfrac{\lVert\Delta p_i\rVert^2}{S_i+q_i}, & q_i\geq 0 \quad \text{(kuyruk/yandan rüzgâr yönü)}\\[6pt]
\dfrac{S_i-q_i}{K_i}, & q_i<0 \quad \text{(karşı rüzgâr yönü)}
\end{cases}
$

İki dal cebirsel olarak eşdeğerdir; işarete göre seçim, pay veya paydada birbirine çok yakın sayıların çıkarılmasını önler. $K_i>0$ şartı her segmentte $\lVert W_i\rVert<V_a$ olmasını gerektirir; koşul sağlanmazsa hesap reddedilir. Sıfır uzunluklu segmentin süresi sıfır kabul edilir.

Analitik gradyan, hava göreli yer değiştirmesi $g_i=\Delta p_i-W_i t_i$ kullanılarak kararlı biçimde hesaplanır:

$
\frac{\partial(V_a t_i)}{\partial\Delta p_i}
=\frac{V_a g_i}{S_i},\qquad
\frac{\partial t_i}{\partial W_i}
=-\frac{t_i g_i}{S_i}
$

Yükseklik kesmesi seçeneğinde $W_i=w_0(z_{orta,i}/z_{ref})^\alpha$ alınır. Bu, sabit hava hızı ve segment başına sabit/irtifaya bağlı rüzgâr kullanan **basitleştirilmiş kinematik modeldir**; türbülans, zamana bağlı hava akışı, aerodinamik kuvvetler veya 6-DoF uçuş dinamiği modeli değildir.

### 3.12 Gerçek arazi deneyinin amaç fonksiyonu

$$J=\underbrace{\sum_i\lVert p_{i+1}-p_i\rVert}_{uzunluk}+\underbrace{100\,w_{e}\,\frac1N\sum_i\big[\max(0,\;h(x_i,y_i)+c-z_i)\big]^2}_{arazi\ cezası}+\underbrace{w_d\sum_i\lVert Q_{i+2}-2Q_{i+1}+Q_i\rVert^2}_{pürüzsüzlük}$$

| Sembol | Ne demek | Değer |
|---|---|---|
| $h(x,y)$ | O noktadaki arazi yüksekliği | USGS verisi, km |
| $z_i$ | Rotanın o noktadaki irtifası | km |
| $c$ | Optimizasyonda hedeflenen yerden yükseklik (kabul şartı 50 m) | 75 m |
| $w_e$ | Arazi cezası ağırlığı (başarısız denemede 3 katına çıkar) | 4000 |
| $w_d$ | Pürüzsüzlük ağırlığı | 2 |
| $N$ | Eğri üzerindeki örnek sayısı | 600 |
| $Q_i$ | Kontrol noktaları | 60 nokta |

---

### 3.13 Zaman parametreleme: örneklenmiş translasyonel kinematik

Mevcut B-spline geometrisi `Kod/zaman_parametreleme.py` ile değiştirilmeden bırakılır; yay uzunluğu boyunca skaler hız profili ve zaman damgaları üretilir. Yerel hız üst sınırı şu koşullarla alınır:

\[
v_i \leq \min\left(v_{\max},\frac{v_{z,\max}}{|t_{z,i}|},\sqrt{\frac{a_{\mathrm{yanal},\max}}{\kappa_i}}\right)
\]

Burada \(t_{z,i}\) birim teğetin dikey bileşeni, \(\kappa_i\) örneklenmiş eğriliktir. Teğetsel ivme için ileri/geri erişilebilirlik geçişleri uygulanır:

\[
v_{i+1}^2 \leq v_i^2 + 2a_{t,\max}\Delta s_i
\]

Segment süresi trapezoidal hız yaklaşımıyla hesaplanır:

\[
\Delta t_i \approx \frac{2\Delta s_i}{v_i+v_{i+1}}
\]

Örneklenmiş hız, ivme, jerk ve yanal ivme limitlerinden biri aşılırsa zaman ekseni tek bir ölçekleme katsayısıyla genişletilir. Başlangıç ve bitiş hızı sıfır tutulur. Bu, seçilen limitler altında bir **kinematik zamanlama katmanıdır**; tam uçuş dinamiği, 6-DoF, yönelim/itki, aerodinamik, rüzgâr veya donanım doğrulaması değildir. Varsayılan sayılar örnektir ve gerçek araç verisiyle kalibre edilmelidir.

### 3.14 Sürekli açıklık sertifikasyonu (örnekler arası güvenlik)

Bir engel için işaretli uzaklık \(d(\mathbf p)\), Öklid uzaklığının işaretli silindir SDF'sidir ve 1-Lipschitz özelliğini sağlar:

\[
|d(\mathbf p_1)-d(\mathbf p_2)|\leq \|\mathbf p_1-\mathbf p_2\|
\]

\([a,b]\) parametre aralığında orta nokta \(m=(a+b)/2\) ve \(\|P'(u)\|\leq V_{\max}\) olduğunda:

\[
d(P(u))\geq d(P(m))-V_{\max}|u-m|
\geq d(P(m))-V_{\max}\frac{b-a}{2}
\]

Bu nedenle aşağıdaki muhafazakâr alt sınır \(d_{\mathrm{alt}}\), tüm aralığın minimum açıklığını sınırlar:

\[
d_{\mathrm{alt}}=d(P(m))-V_{\max}\frac{b-a}{2}
\]

\(d_{\mathrm{alt}}\geq d_{\mathrm{güvenlik}}\) ise aralığın tamamı güvenlidir. Aksi hâlde aralık ikiye bölünür ve tekrar kontrol edilir.

**B-spline hız üst sınırı:** Bir B-spline'in türevi, türev kontrol noktaları \(D_i\) olan bir derece-alt B-spline'dir. Her düğüm aralığında eğri türevi etkin \(D_i\) noktalarının konveks birleşimidir; dolayısıyla:

\[
V_{\max}=\max_{i\in\mathcal A}\|D_i\|,
\qquad
D_i=\frac{p(Q_{i+1}-Q_i)}{t_{i+p+1}-t_{i+1}}
\]

Burada \(p\) B-spline derecesi, \(Q_i\) kontrol noktaları, \(t_i\) düğüm vektörü ve \(\mathcal A\) ilgili düğüm aralığının etkin türev kontrol noktalarıdır. Poligon segmentinde \(V_{\max}\), segment parametresi \([0,1]\) üzerindeki sabit türev normu, yani segment uzunluğudur.

Maksimum alt bölme derinliği veya aralık bütçesi dolarsa sonuç **belirsiz/güvensiz** olur; kod güvenlik sertifikası vermez. Bu, yalnızca mevcut dikey silindir engel modeli ve verilen geometrik eğri için matematiksel bir açıklık sertifikasyonudur; gerçek bina/terrain mesh'i, hareketli engel, hava sahası veya uçuş dinamiği sertifikasyonu değildir.

## 4. Rapordaki grafikler

### Şekil 1: Üç yöntemin 3B rotaları

![3B rotalar](../Kod/results/figures/fig1_3d_trajectories.png)

- **Eksenler:** X ve Y yerdeki konum, Z irtifa (metre).
- **Kırmızı silindirler:** 8 engel.
- **Yeşil daire:** kalkış (5, 5, 8). **Mavi üçgen:** hedef (95, 95, 32).
- **Kırmızı noktalı çizgi:** sadece gradyan. Alçaktan, engellerin arasından gitmeye çalışır ve bir engele girer.
- **Turuncu kesikli çizgi:** sadece PSO. Yükselip güvenli geçer ama doğru parçalarından oluşur.
- **Yeşil düz çizgi:** hibrit. PSO ile aynı koridordan, yumuşak bir eğriyle geçer.
- **Söylenecek cümle:** "PSO doğru koridoru buluyor, gradyan o koridordaki rotayı güzelleştiriyor. Gradyan tek başına koridoru bulamıyor."

### Şekil 2: Üstten görünüş ve irtifa

![Üstten görünüş ve irtifa](../Kod/results/figures/fig2_top_and_altitude.png)

**(a) Üstten görünüş (X–Y):** Sahaya kuşbakışı bakıyoruz. Pembe daireler engeller, çevrelerindeki turuncu kesikli halkalar 3 m güvenlik sınırı. Kırmızı rota engellerin arasında S çizerek ilerler. Yeşil rota sağ alttan tek bir yumuşak yay çizer. Üstten bakınca bir rota dairenin üzerinden geçiyor gibi görünebilir; çarpışma olup olmadığına irtifayla birlikte bakılır.

**(b) İrtifa profili:** Yatay eksen $u$, rotanın yüzde kaçındayız (0 kalkış, 1 hedef). Dikey eksen yükseklik. Gradyan rotası 8 m'den 32 m'ye neredeyse düz tırmanır, yani engellerin boyunun altında kalır. PSO ve hibrit yaklaşık 46–48 m'ye çıkıp sonra iner. Üstteki ve alttaki gri noktalı çizgiler 48 m ve 3 m irtifa sınırları.

### Şekil 3: Eğrilik ve düzgünlük

![Eğrilik ve düzgünlük](../Kod/results/figures/fig3_curvature_and_smoothness.png)

**(a) Eğrilik:** Yatay eksen rotadaki konum, dikey eksen $\kappa$ (ne kadar keskin dönülüyor). Turuncu PSO çizgisi çoğu yerde 0 (düz gidiyor), sonra birden fırlıyor: **her sivri tepe bir köşedir**. Yeşil hibrit çizgisinde tepe yok, en yüksek değeri yaklaşık 0,021: dönüş bütün rotaya yayılmış.

**(b) Parametrik ivme $\lVert p''(u)\rVert$:** Eğrinin ikinci türevinin büyüklüğü. PSO'da köşelerde 6000'e varan sıçramalar var, hibritte çizgi alçak ve sakin. Bu, eğri parametresine göre bir düzgünlük göstergesidir; m/s² cinsinden gerçek uçuş ivmesi değildir.

Not: Köşeli bir çizginin köşesinde eğrilik teorik olarak tanımsızdır. Turuncu tepelerin yüksekliği örneklemeye bağlı yaklaşık (proxy) değerdir.

### Şekil 4: Yakınsama ve iyileşme oranları

![Yakınsama ve iyileşme](../Kod/results/figures/fig4_convergence_and_metrics.png)

**(a) Yakınsama:** Yatay eksen iterasyon, dikey eksen maliyet. Turuncu çizgi ilk aşama (PSO, 120 tur, sol eksen): yaklaşık 10.600'den başlayıp hızla düşer. Yeşil çizgi ikinci aşama (L-BFGS-B, sağ eksen): yaklaşık 441.000'den başlayıp hızla düşer ve düzleşir. **İki aşamanın maliyet fonksiyonları farklıdır**, o yüzden yeşilin yüksekten başlaması rotanın kötüleştiği anlamına gelmez. Eğrinin düzleşmesi "artık iyileşecek bir şey kalmadı", yani yakınsama demektir.

**(b) Sadece PSO'ya göre düşüş:** Her çubuk bir ölçütün yüzde kaç azaldığını gösterir: maksimum dönüş açısı %97,5, maksimum eğrilik %92,9, parametrik ivme yaklaşık %76, parametrik jerk² %99,997. Üstteki kutu rota uzunluğunun neredeyse değişmediğini söyler (150,91 → 151,26 m). Dikkat: bu karşılaştırma köşeli rota ile eğri arasındadır ve PSO tarafındaki değerler proxy'dir. Aynı B-spline üzerinde yapılan daha adil kıyasta eğrilik düşüşü %79'dur (rapor Bölüm 4.2).

### Bölüm 3.5'teki şekil: L-BFGS-B iterasyonları

![L-BFGS-B iterasyonları](aciklama_gorseller/iterasyonlar.png)

**(a)** Aynı rotanın 0, 5, 50 ve 1327. iterasyondaki hali. Turuncu kesikli çizgi PSO taslağından gelen başlangıç, yeşil çizgi son hal. Algoritma rotayı her adımda biraz kaydırarak yumuşatıyor.

**(b)** Maliyet $J$'nin iterasyonla azalışı. Dikey eksen **logaritmik**: her büyük çizgi 10 kat demektir. İlk yaklaşık 100 adımda büyük düşüş olur (441.493 → 1.467), sonrası ince ayardır (1.268'de durur).

### Gerçek arazi şekli

![Gerçek arazi](../Kod/results/figures/fig5_gercek_arazi.png)

**Soldaki harita:** Tennessee'de yaklaşık 30 × 32 km'lik gerçek bir bölge. Renk yüksekliği gösterir: lacivert alçak, yeşil orta, bej ve pembe yüksek. Beyaz daire kalkış, yıldız hedef. Kırmızı kesikli çizgi sadece gradyan (araziye çarpar), turuncu sadece PSO (güvenli ama çok dolanır), mavi hibrit (güvenli ve kısa). Gösterilen koşu seed = 0'dır.

**Sağdaki kesit:** Hibrit rotayı yandan görüyoruz. Kahverengi alan yer, kırmızı noktalı çizgi yer + 50 m güvenlik sınırı, mavi çizgi İHA'nın irtifası, gri kesikli çizgi 900 m tavan. **Başarı şartı:** mavi çizgi kırmızının üstünde ve grinin altında kalmalı.

---

## 5. Sunumdaki grafikler, slayt slayt

| Slayt | Görsel | Ne anlatıyor |
|---|---|---|
| 1 | İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama | Kapak slaytı: BLM 599 dönem projesi başlığı ve sunum girişi |
| 2 | Proje Özeti ve Sunum Akışı | 100×100×50 m alanda 8 silindirik engel için PSO ve L-BFGS-B birleşimli hibrit 3B rota planlama özeti |
| 3 | Literatür Taraması ve Kaynak Yapısı | Toplam 39 kaynak (6 kitap, 22 dergi makalesi, 7 bildiri, 3 tez, 1 web adresi; %2,6 internet oranı) |
| 4 | Tekil Yöntemlerin Sınırlamaları | Yerel optimizasyonun (L-BFGS-B) yerel en küçükte takılması ve PSO'nun köşeli rota üretmesi |
| 5 | İHA Hareket Modeli ve Engel Alanı | 3B konum/yönelim, 8 silindirik engel için işaretli uzaklık alanı, 3,0 m güvenlik payı ve 3–48 m irtifa |
| 6 | Kinematik Büyüklükler ve Engel Mesafe Alanı | Konum p(t), hız, ivme, jerk, eğrilik (κ) tanımları ve işaretli engel mesafe alanı |
| 7 | Gradyan Tabanlı Optimizasyon ve KKT Çerçevesi | Dört maliyet teriminin dengelenmesi, zincir kuralıyla analitik türevler ve KKT çerçevesi |
| 8 | Amaç Fonksiyonunun Dört Terimi ve Analitik Gradyan | 20 kontrol noktası (18 serbest = 54 değişken); uzunluk, pürüzsüzlük, engel güvenliği ve yumuşak dönüş |
| 9 | Kübik B-Spline Parametrizasyonu | 150 örnek nokta yerine C² sürekli kübik B-spline temsili ve düşük boyutlu optimizasyon |
| 10 | İki Aşamalı Hibrit Rota Planlama Akışı | 4 aşamalı akış: ortam/sınır tanımı → PSO (60 parçacık, 120 adım) → L-BFGS-B → güvenlik kontrolü |
| 11 | Benzetim Senaryosu ve Hiperparametreler | 100×100×50 m saha, 8 silindir (r=8–11 m, h=35–48 m), başlangıç (5,5,8), hedef (95,95,32) ve tüm ayarlar |
| 12 | Güvenlik Kabul Kapısı ve Otomatik Kurtarma | Sürekli B-spline eğrisinin 10.000 noktada örneklenerek en yakın engele mesafe kontrolü ve kurtarma |
| 13 | PSO: Bir İterasyonda Ne Oluyor? | 60 parçacıkla bir turda hız güncelleme, konum kaydırma, maliyet ölçümü ve en iyi güncellemesi |
| 14 | PSO: Sayılarla Tek Bir Adım | Tek bir kontrol noktası koordinatında sayısal tur hesabı (y = 37,55 m → 31,84 m; atalet −0,40, bilişsel 0, sosyal −5,31) |
| 15 | L-BFGS-B: Sayılarla Tek Bir Adım | Analitik gradyan hesabı ve kontrol noktasının maliyeti düşürecek ters yönde güncellenmesi (bkz. 3.9) |
| 16 | İterasyonlar İlerledikçe Rota | İki grafik ve tablo: maliyetin 441 binden düşüşü, açıklığın 2,50 m'den 2,81 m (50.), 3,12 m (100.) ve 3,33 m'ye çıkışı |
| 17 | Hibrit Model Temel Performans Kazanımları | Dört sonuç kartı: C² süreklilik (κ_max = 0,0209 m⁻¹, R_min ≈ 47,8 m; PSO'da 41,25° kırıklar) ve eşit 3,72 m güvenlik payı kazanımları |
| 18 | 3B Uzayda Çarpışmasız ve Düzgün Rota | 3B rota grafiği (Şekil 1): Sadece Gradyan engelin içinde (−0,5757 m), PSO köşeli, hibrit yumuşak ve çarpışmasız |
| 19 | Üç Yöntemin Tam Simülasyon Metrikleri | Metrik tablosu ve kutu: üstte tekil senaryoda sekiz çözücü, altta eşit 3,72 m payla 30 tohumlu Monte Carlo sağlamlık testi (30/30) |
| 20 | Tüm Optimizasyon Yöntemleri (seed = 42) | Sekiz yöntemin (2 meta-sezgisel, 1 gradyan, 5 hibrit) aynı saha, amaç fonksiyonu ve güvenlik kapısıyla karşılaştırılması |
| 21 | 30 Tohumda Eşleştirilmiş Karşılaştırma | 30 rastgele tohumla eşleştirilmiş karşılaştırma: hibrit rota uzunlukta ortalama 20,20 m daha kısa (fark -20,20 m); hibrit işlem hattı 0,82 s daha uzun |
| 22 | Basitleştirilmiş Modelde Tahmini Enerji Farkı: %23,5 | Havada kalma süresi, tırmanış ve viraj yavaşlama/hızlanma hesabıyla tahmini enerji ortalama %23,5 daha düşük (ölçüm değil, tahmin) |
| 23 | Kapak (Gerçek arazi: USGS Tennessee) | USGS Tennessee yükselti haritasında 900 m tavanlı deney: sadece gradyan dağa çarpıyor, PSO 22/30 güvenli rota buluyor |
| 24 | Yazılım Yapısı, Testler ve Tekrarlanabilirlik | Yaklaşık 1.100 satırlık çekirdek Python modülü (mesafe alanı, PSO, GA, B-spline, analitik gradyan) ve test yapısı |
| 25 | Türkiye CBS Simülasyon Uygulaması | İstemci tarafında çalışan tek HTML dosyası, Leaflet haritası, 8 harita katmanı ve 3B uçuş penceresi |
| 26 | Kapak (Türkiye uçuş koridorları ve sınır senaryoları) | Beş Türkiye koridoru ve üç sınır senaryosu; engel içeren yedi senaryoda 6 km güvenlik şartı ve 0,09°–1,28° eğim sonuçları |
| 27 | Gerçek İHA Entegrasyon Mimarisi | Eşlik bilgisayarı + uçuş kontrolcüsü iki katmanlı donanım mimarisi, stereo derinlik kamerası / 3B LiDAR algılama |
| 28 | Kapsam, Sınırlılıklar ve Dürüst Okuma | Model kapsamı dışı unsurlar: gerçek uçuş, 6-DoF dinamik, aerodinamik sürükleme, türbülans/zamana bağlı gerçek rüzgâr ve sensör gürültüsü yok; yalnızca basitleştirilmiş sabit/irtifaya bağlı rüzgâr süresi prototipi var |
| 29 | Özet ve Sonraki Adımlar | 3,3276 m minimum açıklıklı C² sürekli yörünge, eşit 3,72 m payla 30/30 güvenlik başarısı özeti ve sonraki adımlar |
| 30 | Seçilmiş Kaynaklar ve Proje Deposu | 39 kaynaklı tam kaynakça özeti, `Kaynaklar/` klasör yapısı ve proje deposu bağlantıları |


---

## 6. Uygulamadaki grafikler

Uygulama: [Türkiye CBS simülatörü](https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html). Tarayıcıda çalışır. **İkinci aşamasında varsayılan çözücü web için yazılmış L-BFGS'tir** (iki döngülü özyineleme, Armijo geri izleme); SciPy L-BFGS-B ile birebir aynı değildir (Wolfe ve Cauchy noktası yok), bu yüzden sayıları rapordaki Python sonuçlarıyla aynı değildir. BB-Momentum karşılaştırma seçeneği olarak durur.

### 6.1 Harita

Gerçek harita üzerinde kalkış, hedef, engeller ve üç yöntemin rotası çizilir. Engeller dört türdür: dağ / yüksek arazi, radar ya da yasak saha (NFZ), havalimanı çevresi (TMA), kule / yüksek yapı. Çoğu simülasyon için üretilmiş temsili engellerdir, resmî havacılık verisi değildir.

### 6.2 3B uçuş penceresi

Aynı rotayı üç boyutlu gösterir. İHA rota boyunca uçurulabilir; kamera İHA'yı takip eder ya da serbest döndürülür, hız 1x / 2x / 4x seçilir. Rotanın araziye ve engellere göre ne kadar yükseldiğini görmeye yarar.

### 6.3 "Grafikler" paneli, 1. grafik: İrtifa

- **Yatay eksen:** rotanın yüzde kaçındayız (%0 kalkış, %100 hedef).
- **Dikey eksen:** İHA'nın irtifası, metre.
- **Kırmızı kesikli:** sadece gradyan. **Sarı kesikli:** sadece PSO. **Yeşil kalın:** hibrit B-spline.
- **Nasıl okunur:** Çizgide kırılma varsa İHA o noktada tırmanışını aniden değiştiriyor demektir. Yumuşak çizgi daha iyidir.

### 6.4 "Grafikler" paneli, 2. grafik: Yakınsama

- **Yatay eksen:** iterasyon. `P0, P1, …` PSO turları, `G0, G1, …` gradyan adımları.
- **Dikey eksen:** maliyet, logaritmik ölçek.
- **Sarı çizgi:** Aşama 1, PSO. **Yeşil çizgi:** Aşama 2, gradyan yönünde (−∇J) iyileştirme.
- **Nasıl okunur:** Çizgi aşağı iniyorsa algoritma daha iyi bir rota buluyor. Düzleştiyse yakınsamıştır.

---

## 7. Kısa sözlük

| Terim | Anlamı |
|---|---|
| Optimizasyon | Bir fonksiyonu en küçük (ya da en büyük) yapan değerleri bulmak |
| İterasyon | Algoritmanın bir turu / bir adımı |
| Yakınsama | Adımlar atıldıkça sonucun artık değişmemesi |
| Gradyan | Fonksiyonun en hızlı arttığı yön. Tersine gidersen azalır |
| Hessian | İkinci türevler matrisi, fonksiyonun eğriliğini verir |
| Yerel minimum | Çevresine göre en alçak ama genelde en alçak olmayabilecek nokta |
| Konveks | Tek çukuru olan fonksiyon |
| Meta-sezgisel | Türev kullanmadan, akıllı deneme-yanılmayla arayan yöntem (PSO, GA) |
| PSO | Parçacık Sürü Optimizasyonu |
| GA | Genetik Algoritma |
| L-BFGS-B | Sınırlı hafızalı, kutu kısıtlı yarı-Newton yöntemi |
| B-spline | Kontrol noktalarıyla tanımlanan yumuşak eğri |
| C² sürekli | Eğrinin kendisi, 1. ve 2. türevi kopmadan devam ediyor: köşe ve ani eğrilik sıçraması yok |
| Seed (tohum) | Rastgele sayıları başlatan sayı. Aynı seed aynı deneyi tekrar üretir |
| Açıklık | Rotanın en yakın engele uzaklığı |
| DEM | Sayısal yükselti modeli: arazinin yükseklik haritası |

## 8. Hocanın sorabileceği sorular

**Gradyan tabanlı optimizasyon bu projenin neresinde?**
İkinci aşamada. Amaç fonksiyonunun analitik gradyanı hesaplanıyor ve L-BFGS-B bu gradyanla 54 değişkeni iyileştiriyor.

**Neden sadece gradyan kullanmadın?**
Fonksiyon konveks değil. Düz çizgiden başlayınca yerel minimuma düşüyor ve rota engelin içinden geçiyor.

**Neden sadece PSO kullanmadın?**
PSO rotası köşeli (41°) ve farklı başlangıçlarda daha uzun ve tutarsızdır (30 deneyde 173,66 ± 21,58 m; hibrit 153,46 ± 5,13 m).

**Model eğittin mi?**
Hayır. Makine öğrenmesi yok. PSO ve GA arama algoritmaları.

**Gerçek veri kullandın mı?**
Arazi deneyinde USGS'in gerçek yükseklik verisini kullandım. Uçuş ise simülasyon.

**Global optimumu bulduğunu garanti edebilir misin?**
Hayır. PSO garanti vermez, L-BFGS-B yereldir. Güvenli ve iyi bir rota buluyoruz.

**Hibrit her açıdan daha mı iyi?**
Hayır. Daha kısa ve daha pürüzsüz, ama 30 deneyde ortalama açıklık payı PSO'dan 0,46 m daha dar ve süre bakımından net bir üstünlüğü yok.


### Sürekli güvenlikte sınırlı geometri belirsizliği

Kullanıcı tarafından verilen toplam konum ve engel-haritası geometri belirsizliği üst sınırı η için nominal işaretli açıklık muhafazakâr biçimde azaltılır:

$$
d_{robust}(P(u)) \ge d_{nominal}(P(m)) - \eta - V_{max}\frac{b-a}{2}.
$$

Uygulamada bu değer `uncertainty_margin_m=η` argümanıdır. η, sensör/konum ve harita geometri belirsizliklerinin toplam deterministik üst sınırı olmalıdır. Standart sapma veya olasılıksal güven aralığı, uygun bir kapsama katsayısıyla deterministik üst sınıra dönüştürülmeden doğrudan kullanılamaz. Varsayılan değer 0 m'dir; mevcut sonuçlar bu nedenle değişmez.
