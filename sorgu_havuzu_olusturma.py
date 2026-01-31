#!/usr/bin/env python3
"""
OpenAlex Tabakalı Örnekleme Sistemi
====================================
Disiplinlerarası geçerliliğe sahip 600 sorgu seti oluşturur.

Metodoloji:
- 6 ana disiplin (Medicine, Computer Science, Social Sciences, Physics, Economics, Environmental Science)
- Her disiplin için Level 2 kavramlar arasından rastgele 100 adet seçim
- Yayın hacmi en yüksek 500 kavram arasından rastgele örnekleme (stratified random sampling)
"""

import requests
import pandas as pd
import time
import random
import sys

# Rastgele örnekleme için seed (tekrarlanabilirlik için)
random.seed(42)

# Hedeflenen 6 Ana Disiplin ve OpenAlex Field ID'leri (Topics API)
# NOT: OpenAlex Concepts deprecated olmuştur, Topics API kullanılmaktadır
FIELDS = {
    "Medicine": "27",
    "Computer Science": "17",
    "Social Sciences": "33",
    "Physics and Astronomy": "31",
    "Economics, Econometrics and Finance": "20",
    "Environmental Science": "23"
}

def get_email():
    """
    Kullanıcıdan email adresi alır veya varsayılan kullanır.
    """
    print("="*60)
    print("OpenAlex API Konfigürasyonu")
    print("="*60)
    email = input("\nOpenAlex API için email adresinizi girin\n(Enter'a basarak atla): ").strip()

    if not email:
        email = "your.email@domain.com"
        print(f"⚠ Uyarı: Varsayılan placeholder kullanılıyor: {email}")
        print("  Daha iyi performans için geçerli email önerilir.\n")
    else:
        print(f"✓ Email ayarlandı: {email}\n")

    return email

def get_top_topics(field_name, field_id, email, sample_size=100, fetch_size=200):
    """
    Belirli bir field altındaki en popüler Topics'lerden rastgele örneklem alır.

    NOT: OpenAlex Concepts deprecated olup, Topics API kullanılmaktadır.
    Topics, eski Level 2 concepts'lere benzer granülaritede konu başlıklarıdır.

    Args:
        field_name: Field adı (örn: "Medicine", "Computer Science")
        field_id: OpenAlex field ID'si (örn: "27", "17")
        email: OpenAlex API email adresi
        sample_size: Seçilecek rastgele topic sayısı (default: 100)
        fetch_size: Önce çekilecek yüksek hacimli topic sayısı (default: 200, API limiti)

    Returns:
        Rastgele seçilmiş topics'lerin listesi
    """
    base_url = "https://api.openalex.org/topics"

    # Topics API: field'a göre filtreleme ve yayın sayısına göre sıralama
    params = {
        "filter": f"field.id:{field_id}",
        "sort": "works_count:desc",  # Yayın sayısına göre azalan sıralama
        "per_page": fetch_size,
        "mailto": email
    }

    print(f"--> {field_name} disiplini için veri toplama işlemi başlatıldı...")
    print(f"    İlk {fetch_size} yüksek hacimli topic çekiliyor...")

    try:
        response = requests.get(base_url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        all_topics = []
        for item in data.get('results', []):
            # Subfield ve domain bilgilerini çıkar
            subfield = item.get('subfield', {})
            domain = item.get('domain', {})

            all_topics.append({
                "Field": field_name,
                "Field_ID": field_id,
                "Query_Name": item.get('display_name'),
                "OpenAlex_ID": item.get('id'),
                "Works_Count": item.get('works_count'),
                "Subfield": subfield.get('display_name', ''),
                "Domain": domain.get('display_name', ''),
                "Description": item.get('description', 'Açıklama mevcut değil')
            })

        # Rastgele örnekleme: yüksek hacimli topics arasından random seçim
        if len(all_topics) > sample_size:
            selected_topics = random.sample(all_topics, sample_size)
            print(f"    ✓ {len(all_topics)} topic arasından rastgele {sample_size} adet seçildi.")
        else:
            selected_topics = all_topics
            print(f"    ⚠ UYARI: Sadece {len(all_topics)} topic bulundu, tümü seçildi.")

        return selected_topics

    except requests.exceptions.RequestException as e:
        print(f"    ✗ HATA: {field_name} verisi çekilemedi. Ayrıntı: {e}")
        return []

def main():
    """
    Ana çalışma döngüsü: Tüm disiplinleri tarar ve sonuçları normalize ederek saklar.
    """
    print("\n")
    print("="*60)
    print("OpenAlex Tabakalı Örnekleme Sistemi (Topics API)")
    print("Disiplinlerarası Geçerliliğe Sahip Sorgu Seti Oluşturma")
    print("="*60)
    print(f"\nHedef: 6 disiplin × 100 rastgele topic = 600 sorgu")
    print(f"Yöntem: Stratified Random Sampling (Topics)")
    print(f"NOT: OpenAlex Concepts deprecated, Topics API kullanılıyor\n")

    # Email konfigürasyonu
    email = get_email()

    all_queries = []

    for name, field_id in FIELDS.items():
        field_topics = get_top_topics(name, field_id, email, sample_size=100, fetch_size=200)
        all_queries.extend(field_topics)
        # API hız limitlerine uyum ve sunucu sağlığı için bekleme süresi
        time.sleep(1)

    if not all_queries:
        print("\n✗ HATA: Hiçbir veri çekilemedi.")
        print("  Lütfen internet bağlantınızı ve email adresini kontrol edin.")
        sys.exit(1)

    # Veriyi analiz edilebilir bir yapıya (DataFrame) dönüştürme
    df = pd.DataFrame(all_queries)

    # İstatistiki Özet
    print("\n" + "="*60)
    print("FIELD (DİSİPLİN) BAZLI VERİ DAĞILIMI")
    print("="*60)
    print(df['Field'].value_counts())
    print(f"\nToplam Topic Sayısı: {len(df)}")

    # Temel istatistikler
    print("\n" + "="*60)
    print("YAYIM HACMİ İSTATİSTİKLERİ")
    print("="*60)
    stats = df.groupby('Field')['Works_Count'].agg(['mean', 'median', 'min', 'max']).round(0)
    print(stats)

    # Veri setini CSV formatında dışa aktarma
    filename = "600_akademik_sorgu_seti_topics.csv"
    df.to_csv(filename, index=False, encoding='utf-8-sig')

    print(f"\n{'='*60}")
    print(f"✓ İşlem Tamamlandı!")
    print(f"✓ {len(df)} adet akademik topic '{filename}' dosyasına kaydedildi.")
    print(f"✓ Rastgele örnekleme seed: 42 (tekrarlanabilir)")
    print(f"✓ Kullanılan API: OpenAlex Topics (Concepts deprecated)")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
