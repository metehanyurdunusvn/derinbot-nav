# DerinBot – Devir Notları (Metehan → Samet)

Bu belge, projenin birinci yarısında (altyapı, robot, dünya, haritalama) yapılanları ve ikinci yarıda
(lokalizasyon, navigasyon) işine yarayacak bilgileri özetler. Paket seçimleri senin; burada sadece
robotun ve dünyanın gerçek değerleri var.

## 1. Durum

| Adım | Durum |
|---|---|
| Repo, 3 paket (`derinbot_description`, `derinbot_gazebo`, `derinbot_navigation`) | ✅ |
| Robot uyarlaması: LiDAR ±175°, odometri etiketi, tekerlek teması, DerinBot görünümü ve farlar | ✅ |
| Yeraltı şehri dünyası (7 bölüm, 2 döngü, loş ışık, doku) | ✅ |
| Haritalama: `mapping.launch.py`, `config/mapper_params.yaml`, `rviz/mapping.rviz` | ✅ |
| Kayıtlı harita: `src/derinbot_navigation/maps/underground_city.{pgm,yaml}` | ✅ |
| Teleop (`derinbot_teleop`) ve otonom haritalama turu (`mapping_tour`) | ✅ |
| Lokalizasyon, navigasyon, `navigation.launch.py` | ⏳ Samet |

## 2. Çalıştırma

```bash
cd ~/derinbot-nav && source /opt/ros/lyrical/setup.bash
colcon build --symlink-install && source install/setup.bash
ros2 launch derinbot_gazebo sim.launch.py              # dünya + robot + RViz
ros2 launch derinbot_navigation mapping.launch.py      # + slam_toolbox (haritalama modu)
ros2 run derinbot_gazebo derinbot_teleop               # yön okları / numpad ile sürüş
```

`sim.launch.py` argümanları: `world`, `x`, `y`, `yaw`, `rviz`. Varsayılan başlangıç: giriş galerisi (−6.5, 0, 0).
`navigation.launch.py` için dünya + robotu bu dosyayı `rviz:=false` ile include ederek açabilirsin
(`mapping.launch.py` aynı şekilde yapıyor).

## 3. Robotun ölçüleri (footprint ve hız ayarları için)

| Ölçü | Değer |
|---|---|
| Gövde (çarpışma kutusu) | x: −0.225…+0.225 m, y: −0.15…+0.15 m (`base_link` gövde merkezinde) |
| Tamponlar (sadece görsel) | x: −0.25…+0.25 m |
| Tekerlekler | x = +0.10 m, y = ±0.175 m, yarıçap 0.07 m; dış kenar y = ±0.195 m |
| Arka caster | x = −0.17 m, küre r = 0.02 m |
| Önerilen footprint (dikdörtgen) | `[[0.25, 0.20], [0.25, -0.20], [-0.25, -0.20], [-0.25, 0.20]]` |
| Çevreleyen yarıçap | ≈ 0.32 m |
| Dönme ekseni | tekerlek aksının ortası: `base_link`'ten +0.10 m önde |
| Sürüş | diferansiyel (yerinde dönebilir), tekerlek aralığı 0.35 m |
| DiffDrive ivme limitleri | 1.0 m/s², 2.0 rad/s² (`derinbot_gazebo.xacro`) |
| Test edilen rahat hızlar | doğrusal 0.25 m/s, açısal 0.6 rad/s; 1.2 m'lik tünel ve kapılarda daha hızlısı riskli |

En dar geçitler: odalara giden yan tüneller ve kapılar **1.2 m**, ana tünel **2.0 m**.
Robot 0.39 m genişliğinde; 1.2 m'lik geçitte her yanda ≈0.4 m kalıyor. Costmap inflation'ını buna göre seçmelisin.

## 4. Frame'ler ve konular

- Frame'ler: `map` (lokalizasyon), `odom`, `base_footprint` (zemin), `base_link` (gövde merkezi, +0.10 m), `lidar_link`.
- `odom → base_footprint`: Gazebo DiffDrive (bridge üzerinden `/tf`, 50 Hz). Robot parçaları: `robot_state_publisher`.
- `/scan`: `sensor_msgs/msg/LaserScan`, 10 Hz, **351 ışın, ±175°** (arkadaki direk yüzünden arkada 10°'lik kör dilim), 0.12–10 m, frame `lidar_link`.
- `/odom`: `nav_msgs/msg/Odometry`, 50 Hz.
- **`/cmd_vel`: `geometry_msgs/msg/TwistStamped`** (bridge bu tipte). `Twist` yayınlanırsa robot hareket etmez;
  seçtiğin navigasyon yığınının stamped yayınladığını kontrol et.
- `use_sim_time: true` bütün düğümlerde (Gazebo `/clock`).

## 5. Kayıtlı harita

- Dosya: `src/derinbot_navigation/maps/underground_city.yaml` (+ `.pgm`), 0.05 m/hücre, 302 × 222 hücre (≈15.1 × 11.1 m).
- Kalite: gerçek geometriyle karşılaştırıldığında harita duvar hücrelerinin %92.5'i 5 cm, %99.7'si 10 cm içinde.
- **Map frame robotun haritalama başlangıç noktasında başlar:** `map = dünya + (6.5, 0)`, yönler aynı.
  Varsayılan başlangıçla açılan simülasyonda robot haritada **(0, 0, 0)** konumundadır.

## 6. Oda hedef noktaları

Robotun yarıçapı (0.30 m) kadar pay bırakılarak ulaşılabilirlikleri kontrol edildi.

| Oda | Dünya (x, y) | Map (x, y) | En yakın engele uzaklık |
|---|---|---|---|
| Giriş galerisi | (−6.5, 0.0) | (0.0, 0.0) | 1.05 m |
| Ahır | (−3.3, 2.7) | (3.2, 2.7) | 0.75 m |
| Şapel | (3.75, 2.9) | (10.25, 2.9) | 0.75 m |
| Depo | (5.0, −3.5) | (11.5, −3.5) | 1.35 m |
| Üzüm işliği | (0.4, −3.0) | (6.9, −3.0) | 0.92 m |
| Mutfak | (−4.5, −4.2) | (2.0, −4.2) | 0.70 m |
| Havalandırma (isteğe bağlı, dar) | (5.9, −0.9) | (12.4, −0.9) | 0.46 m |

## 7. Haritada olmayan engel: düşmüş kaya (test edildi)

Ana tünelin ortasına, kuzey duvarına yakın düşmüş bir kaya: küre r = 0.30 m, dünya (0.0, 0.55).
Tünel 2 m genişliğinde; kayanın yanında **1.25 m** geçit kalıyor, robot local planner ile yanından geçebilir.
Simülasyon çalışırken eklemek için:

```bash
ros2 run ros_gz_sim create -world underground_city -name dusen_kaya -x 0.0 -y 0.55 -z 0.3 -string '<sdf version="1.10"><model name="dusen_kaya"><static>true</static><link name="link"><collision name="c"><geometry><sphere><radius>0.3</radius></sphere></geometry></collision><visual name="v"><geometry><sphere><radius>0.3</radius></sphere></geometry><material><ambient>0.55 0.45 0.34 1</ambient><diffuse>0.55 0.45 0.34 1</diffuse></material></visual></link></model></sdf>'
```

Test: eklemeden önce başlangıç noktasından 3–7° yönündeki LiDAR ölçümleri `inf`; ekledikten sonra ≈6.1 m.
Kayayı sabit istersen aynı modeli world dosyasının bir kopyasına (ör. `underground_city_rockfall.sdf`) ekleyebilirsin.
Örnek senaryo: girişten şapele ya da depoya giden hedef ana tünelden geçer ve kayaya rastlar.

## 8. Lokalizasyon için dünya hakkında bilgiler

- Odaların biçimleri bilerek farklı tasarlandı (kare ahır + tek direk, uzun şapel + 2 sütun + niş, L biçimli mutfak,
  küplü depo). Bir odaya bakarak hangi oda olduğu ayırt edilebilir.
- Benzer görünebilecek yerler: ana tünelin düz kısmı (boyunca kaydırınca benzer tarama) ve 1.2 m'lik kısa yan tüneller.
- Işıklandırma loş ama LiDAR ışıktan etkilenmez; kamera görüntüsü karanlıktır.
- Odometri: tekerlek teması düzeltildikten sonra 720° yerinde dönüşte hata %1.4 (bkz. 9).

## 9. Benim kısmımda yapılan değişiklikler ve sorunlar (rapor için)

### slam_toolbox parametreleri (`config/mapper_params.yaml`, varsayılan: online async)
| Parametre | Varsayılan → DerinBot | Neden |
|---|---|---|
| `use_sim_time` | – → true | Gazebo saati |
| `min_laser_range` / `max_laser_range` | 0 / 20 → 0.12 / 9.5 m | LiDAR menzili 0.12–10 m |
| `scan_buffer_maximum_scan_distance` | 10 → 9.5 m | menzille tutarlı |
| `minimum_travel_distance` / `_heading` | 0.5 m / 0.5 rad → 0.2 m / 0.25 rad | küçük oda, dar tünel: daha sık tarama |
| `minimum_time_interval` | 0.5 → 0.3 s | yavaş robot |
| `map_update_interval` | 5 → 2 s | RViz'de akıcı harita |
| `loop_search_maximum_distance` | 3 → 4 m | döngü kapanışı daha kolay |
| `enable_interactive_mode` | true → false | kullanılmıyor |

### Karşılaşılan sorunlar ve çözümleri
1. **Odometri dönüş hatası (%13):** 4 cm'lik silindir tekerlek zemine kenarından değiyor, etkin tekerlek aralığı
   0.35 yerine ≈0.31 m oluyordu; robot odometrinin sandığından %13 fazla dönüyordu (720° komutta odom 716°, IMU 808°).
   İlk haritalama turunda SLAM yönü kaybetti, harita dönük kopyalarla bozuldu. Çözüm: tekerlek çarpışma genişliği
   5 mm (`wheel_contact_width`); hata %1.4'e düştü (odom 716°, IMU 726°), ikinci tur temiz harita verdi.
2. **Direk kör bölgesi:** LiDAR robotun kendi direğini arkada 0.28 m'de ölçüyordu; SLAM ve costmap için hareketli
   sahte engel. Çözüm: tarama ±175° (351 ışın, 1°).
3. **Odometri frekansı etiketi:** `odom_publisher_frequency` yanlış yazılmıştı, plugin yok sayıyordu;
   `odom_publish_frequency: 50` olarak düzeltildi.
4. **Teleop düğümü çöküyordu:** metot adı `handle`, rclpy `Node`'un iç `handle` özelliğiyle çakışıyordu; ad değiştirildi.
5. **Midterm serası tek oda olduğu için yeterli değildi:** yeni yeraltı şehri dünyası (iki döngü, farklı biçimli odalar).

### Kanıt görselleri (`docs/images/`)
- `mapping_progress.png`: harita oluşurken dört an
- `saved_map.png`: kayıtlı harita
- `map_vs_world_overlay.png`: harita (siyah) ve gerçek geometri (kırmızı)
- `tf_tree_mapping.png`: haritalama sırasında TF ağacı
- `newmap.png`, `newmapfromcamera.png`, `robot_*.png`: dünya ve robot görünümü
- Eksik: haritalama sırasında **RViz ekran görüntüsü** (Metehan kendi ekranında alacak)
