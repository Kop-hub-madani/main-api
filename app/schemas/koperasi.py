from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _BaseRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProfilKoperasi(_BaseRow):
    koperasi_ref: str
    nama_koperasi: str | None = None
    status_registrasi: str | None = None
    bentuk_koperasi: str | None = None
    kategori_usaha: str | None = None
    nik_koperasi: str | None = None
    alamat_lengkap: str | None = None
    kode_pos: str | None = None
    koordinat_dibulatkan: str | None = None
    modal_awal: float | None = None
    sumber_persetujuan: str | None = None
    tentang_koperasi: str | None = None
    pola_pengelolaan: str | None = None
    metode_pengisian: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class AkunBankKoperasi(_BaseRow):
    akun_bank_ref: str
    koperasi_ref: str
    nama_rekening: str | None = None
    nama_bank: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class AnggotaKoperasi(_BaseRow):
    anggota_ref: str
    koperasi_ref: str
    nama: str | None = None
    nik: str | None = None
    kode_wilayah: str | None = None
    jenis_kelamin: str | None = None
    status_keanggotaan: str | None = None
    tanggal_terdaftar: datetime | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None
    file_ktp: str | None = None
    status_akun: str | None = None
    pekerjaan: str | None = None


class AsetKoperasi(_BaseRow):
    aset_ref: str
    koperasi_ref: str
    nama_aset: str | None = None
    tipe_aset: str | None = None
    status: str | None = None
    progres_pembangunan: str | None = None
    foto_utama: str | None = None
    foto_sekunder: str | None = None
    dokumen_utama: str | None = None
    dokumen_sekunder: str | None = None
    dokumen_lainnya: str | None = None
    luas_lahan: float | None = None
    panjang_lahan: float | None = None
    lebar_lahan: float | None = None
    akses_jalan: str | None = None
    koordinat_dibulatkan: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class BarangKeluarProduk(_BaseRow):
    row_id: int | None = None
    transaksi_sample_id: str | None = None
    produk_sample_id: str | None = None
    koperasi_ref: str
    kode_barcode: str | None = None
    tanggal_keluar: datetime | None = None
    status: str | None = None
    nama_produk: str | None = None
    nama_tampilan: str | None = None
    jumlah_keluar: float | None = None
    harga: float | None = None
    total_nilai: float | None = None
    status_transaksi: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class BarangMasukProduk(_BaseRow):
    barang_masuk_ref: str
    produk_sample_id: str | None = None
    koperasi_ref: str
    kode_barcode: str | None = None
    nama_produk: str | None = None
    nama_tampilan: str | None = None
    jumlah_masuk: float | None = None
    jumlah_tersedia: float | None = None
    harga_beli: float | None = None
    harga_jual: float | None = None
    total_biaya: float | None = None
    keterangan: str | None = None
    status: str | None = None
    tanggal_masuk: datetime | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None
    source: Literal["shared", "team"] | None = None


class DokumenKoperasi(_BaseRow):
    dokumen_ref: str
    koperasi_ref: str
    jenis_dokumen_ref: str | None = None
    nomor: str | None = None
    tanggal_berlaku: datetime | None = None
    tanggal_kadaluarsa: datetime | None = None
    alamat_pada_dokumen: str | None = None
    unggahan_dokumen: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class GeraiKoperasi(_BaseRow):
    gerai_ref: str
    koperasi_ref: str
    jenis_gerai_ref: str | None = None
    status_gerai: str | None = None
    foto_gerai: str | None = None
    pengisi: str | None = None
    akses_internet: str | None = None
    akses_listrik: str | None = None
    status_kepemilikan_aset_gerai: str | None = None
    status_pemanfaatan_aset_gerai: str | None = None
    sumber_air_bersih: str | None = None
    jenis_bangunan: str | None = None
    koordinat_dibulatkan: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class InventarisProduk(_BaseRow):
    inventaris_ref: str
    produk_sample_id: str | None = None
    koperasi_ref: str
    nama_produk: str | None = None
    stok: float | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None
    kode_barcode: str | None = None
    source: Literal["shared", "team"] | None = None


class KaryawanKoperasi(_BaseRow):
    karyawan_ref: str
    koperasi_ref: str
    nama: str | None = None
    jabatan: str | None = None
    nomor_hp_karyawan: str | None = None
    jenis_kelamin: str | None = None
    nik: str | None = None
    email: str | None = None
    status_karyawan: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class KbliKoperasi(_BaseRow):
    row_id: int | None = None
    koperasi_ref: str
    kode_kbli: str | None = None
    nama_kbli: str | None = None
    tipe_izin_usaha: str | None = None
    tahun_kbli: str | int | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ModalKoperasi(_BaseRow):
    modal_ref: str
    koperasi_ref: str
    nomor_perjanjian: str | None = None
    tipe_sumber: str | None = None
    nama_sumber: str | None = None
    tipe_modal: str | None = None
    jumlah: float | None = None
    tanggal_diterima: datetime | None = None
    file_perjanjian: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class PengajuanDomain(_BaseRow):
    domain_ref: str
    koperasi_ref: str
    domain_koperasi: str | None = None
    status_verifikasi: str | None = None
    status_domain: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class PengajuanKemitraan(_BaseRow):
    pengajuan_kemitraan_ref: str
    koperasi_ref: str
    nik: str | None = None
    penanggung_jawab: str | None = None
    nomor_penanggung_jawab: str | None = None
    status_permohonan: str | None = None
    bisnis_kemitraan: str | None = None
    paket_kemitraan: str | None = None
    formulir_permohonan: str | None = None
    ktp_penanggung_jawab: str | None = None
    tipe_kemitraan: str | None = None
    catatan: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class PengajuanPembiayaan(_BaseRow):
    pengajuan_pembiayaan_ref: str
    koperasi_ref: str
    nik: str | None = None
    penanggung_jawab: str | None = None
    nomor_penanggung_jawab: str | None = None
    status_permohonan: str | None = None
    formulir_permohonan_pembiayaan: str | None = None
    nominal_permohonan: float | None = None
    tenor: str | None = None
    tujuan_permohonan: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class PengajuanRekeningBank(_BaseRow):
    pengajuan_rekening_ref: str
    koperasi_ref: str
    nik: str | None = None
    penanggung_jawab: str | None = None
    nomor_penanggung_jawab: str | None = None
    status: str | None = None
    kode_bank: str | None = None
    nama_bank: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class PengurusKoperasi(_BaseRow):
    pengurus_ref: str
    koperasi_ref: str
    nama: str | None = None
    jabatan: str | None = None
    status: str | None = None
    no_hp: str | None = None
    nik: str | None = None
    jenis_kelamin: str | None = None
    foto_profil: str | None = None
    email: str | None = None
    alamat: str | None = None
    kode_pos: str | None = None
    tanggal_lahir: datetime | None = None
    status_pendidikan: str | None = None
    periode_mulai: datetime | None = None
    periode_selesai: datetime | None = None
    file_ktp: str | None = None
    sumber_data: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ProdukKoperasi(_BaseRow):
    produk_sample_id: str
    koperasi_ref: str
    kode_barcode: str | None = None
    nama_produk: str | None = None
    unit: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class RatKoperasi(_BaseRow):
    rat_sample_id: str
    koperasi_ref: str
    jenis_sektor_koperasi: str | None = None
    urutan_rat: str | int | None = None
    tahun_buku: str | int | None = None
    tahun_rencana_kerja: str | int | None = None
    tahun_rencana_anggaran: str | int | None = None
    tanggal_rat: datetime | None = None
    jumlah_peserta_rat: int | None = None
    status_rat: str | None = None
    tahap_rat: str | None = None
    laporan_posisi_keuangan: str | None = None
    laporan_hasil_usaha: str | None = None
    rapb_posisi_keuangan: str | None = None
    rapb_hasil_usaha: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class SimpananAnggota(_BaseRow):
    simpanan_ref: str
    koperasi_ref: str
    anggota_ref: str | None = None
    periode_pembayaran: str | None = None
    jumlah_simpanan: float | None = None
    status: str | None = None
    dibuat_pada: datetime | None = None
    dibayar_pada: datetime | None = None


class TransaksiPenjualan(_BaseRow):
    transaksi_sample_id: str
    koperasi_ref: str
    nama_pelanggan: str | None = None
    tanggal_dibuat: datetime | None = None
    total_pembayaran: float | None = None
    status_transaksi: str | None = None
    metode_pembayaran: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ReferensiDokumenKoperasi(_BaseRow):
    jenis_dokumen_ref: str
    nama_dokumen: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ReferensiGeraiKoperasi(_BaseRow):
    jenis_gerai_ref: str
    nama_jenis_gerai: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ReferensiKomoditasDesa(_BaseRow):
    komoditas_ref: str
    kode_wilayah: str | None = None
    nama_komoditas: str | None = None
    luas_area: str | None = None
    volume: str | None = None
    jumlah_sdm_terlibat: int | None = None
    nilai_potensi_desa: float | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ReferensiWilayah(_BaseRow):
    provinsi: str | None = None
    kab_kota: str | None = None
    kecamatan: str | None = None
    desa_kelurahan: str | None = None
    kode_wilayah: str
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ReferensiProfilDesa(_BaseRow):
    kode_wilayah: str
    tahun_populasi: str | int | None = None
    total_penduduk: int | None = None
    penduduk_laki_laki: int | None = None
    penduduk_perempuan: int | None = None
    tahun_pendanaan: str | int | None = None
    anggaran_dana_desa: float | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class KoperasiWilayah(_BaseRow):
    koperasi_ref: str
    kode_wilayah: str | None = None
    provinsi: str | None = None
    kab_kota: str | None = None
    kecamatan: str | None = None
    desa_kelurahan: str | None = None
    dibuat_pada: datetime | None = None
    diperbarui_pada: datetime | None = None


class ProdukSupplyDemand(_BaseRow):
    produk_sample_id: str | None = None
    nama_produk: str | None = None
    unit: str | None = None
    stok: float = 0
    total_masuk: float = 0
    total_keluar: float = 0
    surplus: float = 0
    status: Literal["surplus", "defisit", "seimbang"] = "seimbang"
    is_komoditas_desa: bool = False
    nilai_potensi_desa: float | None = None


class SupplyDemandSummary(_BaseRow):
    wilayah: list[KoperasiWilayah] = []
    total_produk: int = 0
    top_surplus: list[ProdukSupplyDemand] = []
    top_demand: list[ProdukSupplyDemand] = []
    komoditas_desa: list[ReferensiKomoditasDesa] = []


class ProfilKoperasiPublic(ProfilKoperasi):
    supply_demand: SupplyDemandSummary | None = None
    gerai: list[GeraiKoperasi] = []


class SupplyDemandKoperasi(SupplyDemandSummary):
    koperasi: ProfilKoperasi


class AnggotaDetail(AnggotaKoperasi):
    simpanan: list[SimpananAnggota] | None = None
    wilayah: ReferensiWilayah | None = None


class TransaksiDetail(TransaksiPenjualan):
    barang_keluar: list[BarangKeluarProduk] = []


class ProdukTerjualHarian(_BaseRow):
    produk_sample_id: str | None = None
    nama_produk: str | None = None
    jumlah_terjual: float = 0
    total_nilai: float = 0


class RingkasanPenjualanHarian(_BaseRow):
    jumlah_transaksi: int = 0
    total_penjualan: float = 0
    total_item_terjual: float = 0


class PenjualanHarianRiwayat(_BaseRow):
    tanggal: date
    jumlah_transaksi: int = 0
    total_penjualan: float = 0


class TanyaKoperasiRequest(BaseModel):
    pertanyaan: str = Field(min_length=3, max_length=2000)


class TanyaKoperasiResponse(_BaseRow):
    koperasi_ref: str
    nama_koperasi: str | None = None
    pertanyaan: str
    jawaban: str
    confidence: float | None = None
    sumber_data: list[str] = []
    model: str | None = None


class KoperasiSupplyProduk(_BaseRow):
    koperasi_ref: str
    nama_koperasi: str | None = None
    alamat_lengkap: str | None = None
    produk_cocok: list[str] = []
    stok: float = 0
    total_masuk: float = 0
    total_keluar: float = 0
    supply: float = 0
    status: Literal["surplus", "defisit", "seimbang"] = "seimbang"


class ProdukDropdownItem(_BaseRow):
    nama_produk: str
    unit: str | None = None
    jumlah_koperasi: int = 0


class TanyaLogEntry(_BaseRow):
    id: int
    koperasi_ref: str
    nama_koperasi: str | None = None
    pertanyaan: str
    jawaban: str
    confidence: float | None = None
    sumber_data: list[str] = []
    model: str | None = None
    dibuat_pada: datetime | None = None


class PenjualanHarian(_BaseRow):
    koperasi_ref: str
    tanggal_diminta: date
    tanggal_data: date | None = None
    is_fallback: bool = False
    ringkasan: RingkasanPenjualanHarian
    produk_terjual: list[ProdukTerjualHarian] = []
    transaksi: list[TransaksiPenjualan] = []
    riwayat_harian: list[PenjualanHarianRiwayat] = []
