arayüzün temeli tamamen bitti, arayüzde kivy kullanmayı istedim ancak gecikme, kalite ve güncellik problemi vardı. 
Bundan dolayı qt6 tabanlı pyside6 kullandım, qt designer kullanmayarak hem modülerliği artırdım hem de kaliteyi artırdığımı düşünüyorum. Ayrıca thread yapısı kullanarak kameradaki gecikmeyi yok ettim. 
Modüler kod yapısına geçerek kodları ait oldukları class ve dosyalara sınıflandırdım. Aşama 2yi aktif ettim artık aşama 2ye basınca otonom takibi gerçekleştiriyor.

arduino unodaki saçma sorunlarla uğraştım içindeki kodun aynısını attım ve düzeldi. Öncesinde rosu ve rosseriali silip yüklemiştim işe yaramamıştı. bugün sort algoritmasını ekledim sisteme. Yolonun kendi sort algoritmalarını denedim ancak sistemi çok yavaşlattığı ve optimize çalışmadığı için merkeze en yakın olana kitlenme sortu kullandım ve testime göre çalıştı. Arayüze labellar ekledim ve bunla şimdilik %99u bitti. Uygulamadan çıkış butonu, Sistemi kapatma butonu(manuele geçecek) ve stl dosyaları paylaşıldığında angajman butonları eklemek hedeflerim arasında. aşağı bir terminal log dosyası ekleyebilirim? bilemiyorum. 

Uno kodunda beklenmedik crashları yok etmek için koyduğumuz gecikmeleri minimuma indirerek test yaptık, sistem hızlı tepki verdi ancak osilasyon başladı. Aşama butonlarının olası buglarını kaldırdım, çıkış butonu ekledim, joystick kontrolü ve manuel modu ekledim aynı zamanda entegrasyonunu sağladım. Joystick kodunun hassaslığı için hassas kontrol ve limit deadzone bölgesi ekledim. Kendi kendine hareket etme sorunu yok oldu.  


arduino kodları güncellendi rapor geliştirildi delay azald


pikselden mesafe kodunu yazdım aralığı tahmin eder kusursuz tahminde zayıf geliştirilmesi gerek ancak olacak gibi fov derece gibi hesaplamaları düzgün yapınca olur. Belki internette iyi çalışan hazır bir kod vardır

ubuntu 22.04 + ROS2 Humble geçildi. CUDA 12.6, Cudnn, Torch ve Tensor RT kuruldu. Ancak 5050 ekran kartı mimarisi ile CUDA 12.6 Uyumsuz olduğundan 13.0 versiyonu tekrar kuruldu. Bu sayede her şey iyi çalıştı. Arduino ve gerekli kodlar ROS2 ye uygun hale getirildi ve haberleşme sağlandı. Micro ROS2 kütüphanesi ESP 32, Raspberry PI pico, STM32 gibi kartlarla uyumluymuş leonardoya kod yükleyemedim bile sonrasında ESP ile haberleşmeyi sağladım.
