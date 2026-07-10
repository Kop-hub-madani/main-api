# Kop-Hub Madani: Middleware Agregasi dan Verifikasi Pasokan #SatgasProtein Berbasis AI untuk Koperasi Desa

## Metadata Draf Dokumen
* **Judul Ide / Solusi Aplikasi:** Kop-Hub Madani: Middleware Agregasi dan Verifikasi Pasokan #Satgas Protein Berbasis AI untuk Koperasi Desa
* **Fokus Pilar:** Pilar 3: Pemanfaatan Potensi Ekonomi Desa

## Tim Pengusul
1.  **Rifki Hilman Fauzi** (Ketua Tim)
    * **Asal Instansi:** Ekonomi Syariah, IPB University
    * **Peran:** Hustler (Spesialis Bisnis & Ekonomi Syariah)
    * **Latar Belakang Profesional:** Business Strategy & Halal Supply Chain Analyst
2.  **Andrian Reihanuddin** (Anggota Tim)
    * **Asal Instansi:** Computer Science, BINUS University
    * **Peran:** Hacker (Spesialis Backend & Integrasi API)
    * **Latar Belakang Profesional:** Backend Engineer & Data Integration Specialist
3.  **Gregorius Willson** (Anggota Tim)
    * **Asal Instansi:** Computer Science, BINUS University
    * **Peran:** Hacker (Spesialis Artificial Intelligence & Computer Vision)
    * **Latar Belakang Profesional:** AI Developer & Computer Vision Engineer

---

## Problem Statement yang Disasar
Koperasi Desa/Kelurahan Merah Putih (KDMP) memiliki peluang besar menjadi pemasok komoditas strategis #SatgasProtein bagi pasar nasional. Namun, kapasitas tersebut masih tertahan oleh lemahnya agregasi pasokan di tingkat desa: pencatatan setoran anggota masih manual, konsolidasi stok lambat, dan verifikasi fisik komoditas belum terdokumentasi secara cepat. 

Dalam perspektif ekonomi syariah, kondisi ini membuka ruang *gharar* (ketidakpastian kuantitas dan kondisi barang), *jahalah* (ketidakjelasan informasi pasokan), dan *tadlis* (ketidaksesuaian antara klaim dan kondisi fisik komoditas). Akibatnya, koperasi sulit memastikan ketersediaan stok riil, buyer lintas daerah ragu mempercayai kualitas pasokan, dan peluang koperasi untuk naik kelas sebagai agregator pangan nasional menjadi terhambat. 

Oleh karena itu, KDMP membutuhkan infrastruktur digital yang mampu mempercepat konsolidasi stok anggota sekaligus memverifikasi kuantitas dan kualitas komoditas secara *real-time*, sehingga koperasi memiliki stok kolektif yang kredibel, siap diperdagangkan lintas daerah, dan layak dipercaya sebagai pemasok protein nasional.

---

## Deskripsi Solusi Teknis & Kebaruan Ide
Kop-Hub Madani adalah purwarupa middleware agregasi dan verifikasi pasokan #SatgasProtein untuk Koperasi Desa/Kelurahan Merah Putih (KDMP). Solusi ini dirancang untuk memperkuat integritas *Halal Value Chain* pada tahap agregasi, validasi, dan pelepasan pasokan koperasi melalui kombinasi kecerdasan buatan dan prinsip ekonomi syariah.

Kebaruan Kop-Hub Madani terletak pada posisinya yang bukan sekadar alat digitalisasi administratif, melainkan instrumen mitigasi *gharar*, *jahalah*, dan *tadlis* dalam perdagangan pangan lintas daerah. Setiap setoran komoditas anggota diubah menjadi rekam pasokan tervalidasi yang *API-ready* untuk diintegrasikan ke microsite KDMP (sesuai SE Kemenkop No. 3/2025), sehingga koperasi memiliki basis data stok yang transparan, dapat dilacak, dan siap ditawarkan ke buyer nasional.

Sistem bekerja melalui dua lapisan antarmuka AI yang saling melengkapi:

1.  **NLP (Voice-to-Text) untuk Agregasi Pasokan Cepat**
    Anggota cukup menyampaikan setoran secara lisan, misalnya *"setor 200 butir telur hari ini"*. Sistem otomatis mengekstrak jenis komoditas, jumlah, dan waktu setoran untuk memperbarui stok kolektif koperasi secara *real-time*. Mekanisme ini menurunkan hambatan literasi digital sekaligus mengurangi ketergantungan pada pencatatan manual.
    
2.  **Computer Vision (ComVis) untuk Validasi Fisik Komoditas**
    Kamera ponsel digunakan untuk memindai tray komoditas. Algoritma menghitung kuantitas visual dan mencocokkannya dengan klaim suara anggota. Proses ini menghasilkan status verifikasi (*match*, *mismatch*, atau *pending review*) serta rekam visual pendukung sebelum komoditas dilepas ke buyer luar desa.

Hasil verifikasi kemudian ditampilkan dalam dashboard stok koperasi berupa jumlah stok kolektif, riwayat setoran anggota, status validasi tiap batch, dan rekam jejak komoditas yang siap dipasarkan. Dengan arsitektur ini, Kop-Hub Madani membantu KDMP bertransformasi dari koperasi administratif menjadi agregator pasokan yang lebih akuntabel, efisien, dan selaras dengan *maqashid syariah*, khususnya dalam *hifz al-mal* (perlindungan harta) dan *hifz al-nafs* (perlindungan kualitas pangan dan keselamatan masyarakat).
