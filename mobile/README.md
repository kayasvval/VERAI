# VERAI Mobil Uygulama Kurulumu

Bu klasör, VERAI Premium projenizi mobil uygulama haline getirmek için gerekli dosyaları içerir. Üç ana aşamalı bir çözüm uygulanmıştır:

## 1. PWA (En Hızlı Çözüm) - TAMAMLANDI
Siteniz artık bir **Progressive Web App (PWA)** özelliklerine sahip.
- **Nasıl Kurulur?**
  1. Telefonunuzun tarayıcısından (Chrome veya Safari) sitenize gidin.
  2. Tarayıcı menüsünden **"Ana Ekrana Ekle"** (Add to Home Screen) butonuna basın.
  3. Uygulama tıpkı gerçek bir uygulama gibi bir ikonla yüklenir ve üst bar olmadan premium bir deneyim sunar.

## 2. Flutter WebView Wrapper (Gerçek APK) - DOSYALAR HAZIR
Gerçek bir `.apk` veya Apple için `.ipa` dosyası üretmek isterseniz `mobile/` klasöründeki kodları kullanabilirsiniz.
- **Nasıl Kullanılır?**
  1. Flutter yüklü bir bilgisayarda projenizi açın.
  2. `lib/main.dart` içindeki `startUrl` kısmını kendi sunucu adresinizle değiştirin.
  3. `flutter build apk` komutu ile uygulamanızı oluşturun.

## 3. Yerel Test İçin İpuçları
Telefonunuzdan `localhost:8001` adresine doğrudan ulaşamazsınız. Test etmek için:
- **Aynı Wi-Fi:** Bilgisayarınızın yerel IP adresini (örn: `192.168.1.10:8001`) kullanın.
- **Ngrok:** `ngrok http 8001` komutu ile geçici bir internet adresi alabilir ve bu adresi telefonunuza yazarak her yerden ulaşabilirsiniz.

---
**Not:** PWA aktif edilmesi için `manifest.json` ve `sw.js` dosyaları `static/` klasörüne eklenmiş ve `index.html` güncellenmiştir.
