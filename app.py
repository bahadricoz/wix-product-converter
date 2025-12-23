import io
from typing import List, Tuple

import pandas as pd
import streamlit as st


def truncate_description(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return text[:32000]


def normalize_images(image_field: str) -> str:
    if not isinstance(image_field, str) or not image_field.strip():
        return ""
    prefix = "https://static.wixstatic.com/media/"
    parts = [p.strip() for p in image_field.split(";") if p.strip()]
    parts = parts[:10]
    return ";".join(f"{prefix}{p}" for p in parts)


def extract_option_value(raw: str) -> str:
    if not isinstance(raw, str):
        return ""
    # Wix renk formatı "#hex:Ad"; diğer durumlarda metni olduğu gibi al.
    if ":" in raw:
        return raw.split(":", 1)[1].strip()
    return raw.strip()


def build_output_row(
    store_name: str,
    handle_id: str,
    name: str,
    description: str,
    price: str,
    discounted_price: str,
    cost: str,
    sku: str,
    brand: str,
    categories: str,
    images: str,
    stock: str,
    row_type: str,
    opt1_name: str,
    opt1_value: str,
    opt2_name: str,
    opt2_value: str,
    opt3_name: str,
    opt3_value: str,
) -> List[str]:
    channel = f"Satış Kanalı:{store_name}"
    min_qty = f"Sepet Başına Minimum Alma Adeti:{store_name}"
    max_qty = f"Sepet Başına Maksimum Alma Adeti:{store_name}"
    return [
        handle_id,  # Ürün Grup ID
        sku,  # Varyant ID
        name,  # İsim
        description,  # Açıklama
        price,  # Satış Fiyatı
        discounted_price,  # İndirimli Fiyatı
        cost,  # Alış Fiyatı
        "",  # Barkod Listesi
        sku,  # SKU
        "",  # Silindi mi?
        brand,  # Marka
        categories,  # Kategoriler
        "",  # Etiketler
        images,  # Resim URL
        "",  # Metadata Başlık
        "",  # Metadata Açıklama
        "",  # Slug
        stock,  # Stok:Ana Depo
        row_type,  # Tip
        opt1_name,  # Varyant Tip 1
        opt1_value,  # Varyant Değer 1
        opt2_name,  # Varyant Tip 2
        opt2_value,  # Varyant Değer 2
        "",  # Desi
        "",  # HS Kod
        "",  # Birim Ürün Miktarı
        "",  # Ürün Birimi
        "",  # Satılan Ürün Miktarı
        "",  # Satılan Ürün Birimi
        "",  # Google Ürün Kategorisi
        "",  # Tedarikçi
        "true",  # Stoğu Tükenince Satmaya Devam Et
        "",  # Satış Kanalı:{mağaza}
        "",  # Sepet Başına Minimum Alma Adeti:{mağaza}
        "",  # Sepet Başına Maksimum Alma Adeti:{mağaza}
        "true",  # Varyant Aktiflik
    ]


def process_wix_csv(file_content: io.BytesIO, store_name: str) -> Tuple[pd.DataFrame, List[str]]:
    warnings: List[str] = []
    df = pd.read_csv(file_content)

    required_cols = {"handleId", "fieldType"}
    if not required_cols.issubset(df.columns):
        missing = required_cols - set(df.columns)
        raise ValueError(f"Gerekli sütunlar eksik: {', '.join(missing)}")

    output_rows: List[List[str]] = []
    for handle_id, group in df.groupby("handleId"):
        product_rows = group[group["fieldType"] == "Product"]
        variant_rows = group[group["fieldType"] == "Variant"]

        if product_rows.empty and variant_rows.empty:
            warnings.append(f"{handle_id} için geçerli Product/Variant yok, atlandı.")
            continue

        product = product_rows.iloc[0] if not product_rows.empty else None
        if product is None and not variant_rows.empty:
            warnings.append(f"{handle_id} için Product satırı yok, Variant atlandı.")
            continue

        name = str(product.get("name", "") or "")
        description = truncate_description(product.get("description", ""))
        images = normalize_images(product.get("productImageUrl", ""))
        categories = str(product.get("collection", "") or "")
        brand = str(product.get("brand", "") or "")
        price = str(product.get("price", "") or "")
        discounted_price = str(product.get("discountValue", "") or "")
        cost = str(product.get("cost", "") or "")
        stock = str(product.get("inventory", "") or "")

        opt1_name = str(product.get("productOptionName1", "") or "")
        opt2_name = str(product.get("productOptionName2", "") or "")
        opt3_name = str(product.get("productOptionName3", "") or "")

        if not variant_rows.empty:
            for _, variant in variant_rows.iterrows():
                sku = str(variant.get("sku", "") or "")
                v_price = str(variant.get("price", "") or "") or price
                v_cost = str(variant.get("cost", "") or "") or cost
                v_stock = str(variant.get("inventory", "") or "") or stock

                v_opt1_val = extract_option_value(variant.get("productOptionDescription1", ""))
                v_opt2_val = extract_option_value(variant.get("productOptionDescription2", ""))
                v_opt3_val = extract_option_value(variant.get("productOptionDescription3", ""))

                row = build_output_row(
                    store_name=store_name,
                    handle_id=handle_id,
                    name=name,
                    description=description,
                    price=v_price,
                    discounted_price=discounted_price,
                    cost=v_cost,
                    sku=sku or handle_id,
                    brand=brand,
                    categories=categories,
                    images=images,
                    stock=v_stock,
                    row_type="Variant",
                    opt1_name=opt1_name,
                    opt1_value=v_opt1_val,
                    opt2_name=opt2_name,
                    opt2_value=v_opt2_val,
                    opt3_name=opt3_name,
                    opt3_value=v_opt3_val,
                )
                output_rows.append(row)
        else:
            sku = str(product.get("sku", "") or "")
            row = build_output_row(
                store_name=store_name,
                handle_id=handle_id,
                name=name,
                description=description,
                price=price,
                discounted_price=discounted_price,
                cost=cost,
                sku=sku or handle_id,
                brand=brand,
                categories=categories,
                images=images,
                stock=stock,
                row_type="Product",
                opt1_name="",
                opt1_value="",
                opt2_name="",
                opt2_value="",
                opt3_name="",
                opt3_value="",
            )
            output_rows.append(row)

    headers = [
        "Ürün Grup ID",
        "Varyant ID",
        "İsim",
        "Açıklama",
        "Satış Fiyatı",
        "İndirimli Fiyatı",
        "Alış Fiyatı",
        "Barkod Listesi",
        "SKU",
        "Silindi mi?",
        "Marka",
        "Kategoriler",
        "Etiketler",
        "Resim URL",
        "Metadata Başlık",
        "Metadata Açıklama",
        "Slug",
        "Stok:Ana Depo",
        "Tip",
        "Varyant Tip 1",
        "Varyant Değer 1",
        "Varyant Tip 2",
        "Varyant Değer 2",
        "Desi",
        "HS Kod",
        "Birim Ürün Miktarı",
        "Ürün Birimi",
        "Satılan Ürün Miktarı",
        "Satılan Ürün Birimi",
        "Google Ürün Kategorisi",
        "Tedarikçi",
        "Stoğu Tükenince Satmaya Devam Et",
        f"Satış Kanalı:{store_name}",
        f"Sepet Başına Minimum Alma Adeti:{store_name}",
        f"Sepet Başına Maksimum Alma Adeti:{store_name}",
        "Varyant Aktiflik",
    ]

    result_df = pd.DataFrame(output_rows, columns=headers)
    return result_df, warnings


def main():
    st.title("Wix → ikas CSV Dönüştürücü")
    st.write("Wix ürün CSV dosyasını yükleyin, mağaza adını girin ve ikas formatında indirin.")

    store_name = st.text_input("Mağaza adı", value="")
    uploaded = st.file_uploader("Wix CSV yükle", type=["csv"])

    if st.button("Dönüştür"):
        if not store_name:
            st.error("Mağaza adını girin.")
            return
        if not uploaded:
            st.error("CSV dosyası yükleyin.")
            return
        try:
            df, warnings = process_wix_csv(uploaded, store_name)
        except Exception as exc:
            st.error(f"Dönüştürme hatası: {exc}")
            return

        st.success(f"Dönüşüm tamamlandı. Toplam satır: {len(df)}")
        if warnings:
            st.warning("Atlanan satırlar / uyarılar:\n" + "\n".join(warnings))

        csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="ikas CSV'yi indir",
            data=csv_bytes,
            file_name="ikas_output.csv",
            mime="text/csv",
        )

        with st.expander("Önizleme"):
            st.dataframe(df.head(50))


if __name__ == "__main__":
    main()

