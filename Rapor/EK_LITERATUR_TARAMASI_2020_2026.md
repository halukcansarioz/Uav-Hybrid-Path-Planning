# Ek Literatür Taraması: 2020–2026

Bu ek, mevcut 38 kaynağa ilave olarak seçilen 15 akademik çalışmayı değerlendirir. Yeni kaynaklar [39]–[53] numaralarıyla mevcut kaynakçanın devamıdır. Çalışmaların tamamı dergi makalesi veya hakemli konferans bildirisidir; yalnızca yayıncı, DOI veya üniversite araştırma sayfalarında doğrulanabilen bibliyografik bilgiler kullanılmıştır.

## 1. Global rota araması ve meta-sezgisel hibrit yöntemler

İHA rota planlaması, özellikle üç boyutlu ve engelli ortamlarda geniş bir çözüm uzayına sahiptir. Jiang ve arkadaşlarının evrimsel hesaplama taraması [40] ile Agrawal ve arkadaşlarının meta-sezgisel yöntemlere ilişkin sistematik incelemesi [41], algoritmaların çözüm uzayını keşfetme gücünü, yerel optimumlara takılma sorununu, gerçek zamanlı çalışma ihtiyacını ve statik/dinamik engellerle başa çıkma farklılıklarını tartışır. Meng ve arkadaşlarının kapsamlı 2025 incelemesi [53], deterministik, örneklemeli, biyolojik esinli ve bütünleşik yöntemleri; güvenlik, görev hedefi ve güç tüketimi gibi ölçütlerle birlikte ele alır.

Deng ve arkadaşları [47], PSO ile genetik algoritma fikirlerini birleştirerek doğrudan üç boyutlu İHA rota planlama problemi üzerinde çalışır. Lou ve arkadaşlarının HHPSO yöntemi [46], parçacıkların değişkenleri olarak kübik B-spline kontrol noktalarını kullanır; bu nedenle yalnızca waypoint tabanlı aramadan farklı biçimde eğri geometrisini de meta-sezgisel aramaya dahil eder. Xiong ve arkadaşlarının çalışması [48], sürü/organizma tabanlı yöntemlerle sinüs-kosinüs ve PSO yaklaşımını birleştirerek drone 3B rota planlamayı hedefler. Yi, Sun ve Chu [50] ise PSO'yu bakteriyel besin arama ve genetik operatörlerle birleştiren üç boyutlu rota planlama yaklaşımı sunar.

Bu kaynaklar, PSO'nun global arama ve keşif için kullanılmasını destekler; ancak her biri aynı algoritmayı veya aynı problem varsayımlarını kullanmaz. Özellikle hibrit meta-sezgisel çalışmaların sonuçları, PSO + L-BFGS-B yaklaşımının doğrudan deneysel kanıtı olarak aktarılmamalıdır. Bunlar, alternatif global arama stratejileri ve karşılaştırmalı yöntemler olarak kullanılmalıdır.

## 2. B-spline ve gradyan tabanlı yerel yörünge iyileştirme

Bu projenin gradyan tabanlı aşaması bakımından en yakın çalışmalar, B-spline eğrilerini optimizasyon değişkeni olarak kullanan ve engel uzaklığına ilişkin maliyet/gradient bilgisiyle düzgün yörünge oluşturan çalışmalardır. Mevcut kaynak [18], mesafe gradyanları ve L-BFGS tabanlı yerel optimizasyonla İHA rotalarını iyileştirmeyi ele alır. Xu ve arkadaşlarının ICRA 2023 bildirisi [44], görsel algıdan elde edilen hareketli engel bilgisini gradyan tabanlı B-spline yörünge optimizasyonuna bağlar; bildirilen çalışma simülasyon ve fiziksel deneyleri de içerir. Bu yönüyle, yalnızca statik engel haritasına dayalı yöntemlerden daha ileri bir problem kurulumunu temsil eder.

Fu ve arkadaşları [39], sabit kanatlı İHA için hareketli engellerin tahminini gradyan tabanlı çevrim içi yörünge yeniden planlamasına dahil eder. Amaç fonksiyonunda engel kaçınma, kinematik/dinamik uygulanabilirlik, referans yörüngeye yakınlık ve yörünge düzgünlüğü birlikte ele alınır. Liu ve arkadaşları [43], üç boyutlu çarpışma kaçınmayı geliştirilmiş yapay potansiyel alan ve B-spline sınır eğrisiyle birleştirir. Du ve arkadaşlarının 2026 tarihli çalışması [19] ise mevcut kaynakçada zaten bulunmaktadır ve sabit kanatlı İHA'lar için B-spline ile gradyan tabanlı çok aşamalı planlamayı inceler.

Bu literatür, B-spline ve gradyan tabanlı yörünge iyileştirmenin bilinen ve aktif bir araştırma çizgisi olduğunu gösterir. Bu nedenle projenin katkısı “ilk kez PSO ile gradyan yöntemini birleştirmek” şeklinde sunulmamalıdır. Daha savunulabilir konumlandırma; belirli bir PSO başlangıç üretimi, analitik gradyanlı L-BFGS-B yerel iyileştirmesi, ayrı sürekli açıklık kabul denetimi ve eşleştirilmiş çoklu tohum değerlendirmesinin aynı deney çerçevesinde bir araya getirilmesidir.

## 3. Üç boyutlu engel kaçınma, çok amaçlı optimizasyon ve enerji

Aiello, Valavanis ve Rizzo [45], sabit kanatlı İHA'lar için karmaşık üç boyutlu ortamlarda enerji verimli yol planlamayı inceler. Bu çalışma, enerji maliyetinin rota uzunluğundan ibaret olmadığını; geometri, uçuş kısıtları ve zaman parametrelerinin birlikte ele alınması gerektiğini tartışmak için yararlıdır. Quadt ve arkadaşlarının derlemesi [42], İHA rota planlamasındaki birden fazla ve birbiriyle çatışabilen hedefleri değerlendirir. Bu kaynak, rota uzunluğu, güvenlik açıklığı, düzgünlük, enerji ve görev süresi gibi ölçütlerin neden ayrı ayrı raporlanması gerektiğini gerekçelendirebilir.

Huang ve arkadaşlarının Bi-APF-RRT* çalışması [52], üç boyutlu İHA rota planlamasında yapay potansiyel alanı çift yönlü RRT* ile birleştirir. Debnath ve arkadaşları [51], genetik algoritma ile geometrik engel kaçınma mekanizmasını görev rotası bağlamında birleştirir. Bu iki çalışma, PSO + L-BFGS-B yaklaşımının dışında kalan yöntem ailelerini karşılaştırma ve tartışma olanağı sağlar.

## 4. Projenin literatüre göre konumu ve dikkat edilmesi gereken sınırlar

Yeni çalışmalar [46], [47] ve [49], 3B İHA rotalarında hibrit meta-sezgisel yöntemler ile B-spline temsilinin zaten kullanıldığını gösterir. Özellikle Gupta ve Verma [49], PSO ile Coyote Optimization Algorithm'i birleştirip elde edilen rotayı kübik B-spline ile yumuşatır. Dolayısıyla projenin yenilik iddiası, yalnızca “global meta-sezgisel + düzgünleştirme” fikrine dayandırılmamalıdır.

Projenin daha net katkı ifadesi şu şekilde kurulabilir: **PSO ile elde edilen global taslak rotanın, analitik gradyan kullanan L-BFGS-B ile kübik B-spline kontrol noktaları üzerinden yerel olarak iyileştirilmesi; sonucun optimizasyondan bağımsız sürekli engel açıklığı denetiminden geçirilmesi ve yöntemin eşleştirilmiş çoklu tohum deneyleriyle karşılaştırılması.** Bu, mevcut deney düzeneğinin kapsamını tarif eder; alan genelinde ilk olma iddiası değildir.

Ayrıca mevcut uygulamadaki parametrik düzgünlük terimleri, normalize eğri parametresine göre hesaplanıyorsa fiziksel zamana bağlı ivme ve jerk ile özdeş değildir. Basitleştirilmiş enerji modeli de gerçek uçuşta ölçülmüş enerji tasarrufu veya aerodinamik optimum kanıtı değildir. Bu sınırlar rapor ve sunumda açıkça korunmalıdır. Gerçek dinamik engeller, rüzgâr, sensör belirsizliği, motor-pervane modeli ve fiziksel uçuş deneyi gelecek çalışma olarak belirtilmelidir.

## 5. Yeni kaynakların konuya göre önem derecesi

- **Doğrudan ve çok yüksek ilişki:** [39], [43], [44], [46], [47], [49], [52]. Bu çalışmalar gradyan/B-spline yörünge iyileştirme veya doğrudan 3B İHA rota planlama ve hibrit arama içerir.
- **Yüksek ilişki:** [40], [41], [45], [48], [50], [53]. Bunlar global arama, hibrit meta-sezgisel algoritmalar, enerji veya kapsamlı literatür değerlendirmesi için önemlidir.
- **Destekleyici çok amaçlı planlama kaynağı:** [42]. Güvenlik, görev maliyeti, rota ve diğer hedeflerin birlikte tartışılması için kullanılabilir.
- **Destekleyici alternatif yöntem:** [51]. GA ve geometrik engel kaçınma ile karşılaştırma amacıyla yararlıdır.

## 6. Yeni kaynaklar [39]–[53]

[39] Fu, Q., Zhao, W., Fang, S., Zhu, Y., Li, J., & Chen, Q. (2024). Online Trajectory Replanning for Avoiding Moving Obstacles Using Fusion Prediction and Gradient-Based Optimization. *Applied Sciences, 14*(18), 8339. https://doi.org/10.3390/app14188339

[40] Jiang, Y., Xu, X.-X., Zheng, M.-Y., & Zhan, Z.-H. (2024). Evolutionary Computation for Unmanned Aerial Vehicle Path Planning: A Survey. *Artificial Intelligence Review, 57*, 267. https://doi.org/10.1007/s10462-024-10913-0

[41] Agrawal, S., Patle, B. K., & Sanap, S. S. (2024). A Systematic Review on Metaheuristic Approaches for Autonomous Path Planning of Unmanned Aerial Vehicles. *Drone Systems and Applications, 12*, 1–28. https://doi.org/10.1139/dsa-2023-0093

[42] Quadt, T., Lindelauf, R., Voskuijl, M., Monsuur, H., & Čule, B. (2024). Dealing with Multiple Optimization Objectives for UAV Path Planning in Hostile Environments: A Literature Review. *Drones, 8*(12), 769. https://doi.org/10.3390/drones8120769

[43] Liu, M., Zhang, H., Yang, J., Zhang, T., Zhang, C., & Bo, L. (2024). A Path Planning Algorithm for Three-Dimensional Collision Avoidance Based on Potential Field and B-Spline Boundary Curve. *Aerospace Science and Technology*, Article 108763. https://doi.org/10.1016/j.ast.2023.108763

[44] Xu, Z., Xiu, Y., Zhan, X., Chen, B., & Shimada, K. (2023). Vision-Aided UAV Navigation and Dynamic Obstacle Avoidance Using Gradient-Based B-Spline Trajectory Optimization. In *2023 IEEE International Conference on Robotics and Automation (ICRA)*, 1214–1220. https://doi.org/10.1109/ICRA48891.2023.10160638

[45] Aiello, G., Valavanis, K. P., & Rizzo, A. (2022). Fixed-Wing UAV Energy Efficient 3D Path Planning in Cluttered Environments. *Journal of Intelligent & Robotic Systems, 105*, 60. https://doi.org/10.1007/s10846-022-01608-1

[46] Lou, J., Ding, R., & Wu, W. (2024). HHPSO: A Heuristic Hybrid Particle Swarm Optimization Path Planner for Quadcopters. *Drones, 8*(6), 221. https://doi.org/10.3390/drones8060221

[47] Deng, L., Chen, H., Zhang, X., & Liu, H. (2023). Three-Dimensional Path Planning of UAV Based on Improved Particle Swarm Optimization. *Mathematics, 11*(9), 1987. https://doi.org/10.3390/math11091987

[48] Xiong, T., Li, H., Ding, K., Liu, H., & Li, Q. (2023). A Hybrid Improved Symbiotic Organisms Search and Sine-Cosine Particle Swarm Optimization Method for Drone 3D Path Planning. *Drones, 7*(10), 633. https://doi.org/10.3390/drones7100633

[49] Gupta, H., & Verma, O. P. (2023). A Novel Hybrid Coyote–Particle Swarm Optimization Algorithm for Three-Dimensional Constrained Trajectory Planning of Unmanned Aerial Vehicle. *Applied Soft Computing, 147*, 110776. https://doi.org/10.1016/j.asoc.2023.110776

[50] Yi, J., Sun, X., & Chu, H. (2023). Hybrid Particle Swarm Optimisation Approach for 3D Path Planning of UAV. *International Journal of Bio-Inspired Computation, 22*(4), 227–236. https://doi.org/10.1504/IJBIC.2023.136105

[51] Debnath, D., Vanegas, F., Boiteau, S., & Gonzalez, F. (2024). An Integrated Geometric Obstacle Avoidance and Genetic Algorithm TSP Model for UAV Path Planning. *Drones, 8*(7), 302. https://doi.org/10.3390/drones8070302

[52] Huang, Y., Li, H., Dai, Y., Lu, G., & Duan, M. (2024). A 3D Path Planning Algorithm for UAVs Based on an Improved Artificial Potential Field and Bidirectional RRT*. *Drones, 8*(12), 760. https://doi.org/10.3390/drones8120760

[53] Meng, W., Zhang, X., Zhou, L., Guo, H., & Hu, X. (2025). Advances in UAV Path Planning: A Comprehensive Review of Methods, Challenges, and Future Directions. *Drones, 9*(5), 376. https://doi.org/10.3390/drones9050376
