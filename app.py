import base64
import io
import json
import re
import requests
import pandas as pd
import streamlit as st
from pydantic import BaseModel, Field


class InvoiceData(BaseModel):
    vendor_name: str = Field(description="Name of the vendor or shop")
    invoice_number: str = Field(description="Invoice or bill number")
    invoice_date: str = Field(description="Date on the invoice")
    gstin: str = Field(description="Vendor GSTIN if present, else empty string")
    total_amount: float = Field(description="Total invoice amount as a number")


st.set_page_config(page_title="Bill to Excel AI", layout="wide")
st.title("Invoice to Excel AI Extractor")

uploaded_files = st.file_uploader(
    "Upload invoice images or PDFs",
    type=["png", "jpg", "jpeg", "pdf"],
    accept_multiple_files=True,
)

if uploaded_files and st.button("Extract Invoices"):
    api_key = st.secrets.get("OPENROUTER_API_KEY", "")
    if not api_key:
        st.error("Missing OPENROUTER_API_KEY in Streamlit secrets.")
    else:
        rows = []
        with st.spinner("Reading bills..."):
            for uploaded_file in uploaded_files:
                file_bytes = uploaded_file.getvalue()
                mime_type = uploaded_file.type or "application/octet-stream"
                if mime_type == "image/jpg":
                    mime_type = "image/jpeg"

                b64_data = base64.b64encode(file_bytes).decode("utf-8")
                data_url = f"data:{mime_type};base64,{b64_data}"

                try:
                    resp = requests.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": "openrouter/free",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": [
                                        {
                                            "type": "text",
                                            "text": (
                                                "Extract JSON only with keys: vendor_name, invoice_number, "
                                                "invoice_date, gstin, total_amount (number). Use empty string if missing."
                                            ),
                                        },
                                        {"type": "image_url", "image_url": {"url": data_url}},
                                    ],
                                }
                            ],
                        },
                        timeout=60,
                    )
                    resp.raise_for_status()
                    content = resp.json()["choices"][0]["message"]["content"]
                    match = re.search(r"\{.*\}", content, re.S)
                    parsed_dict = json.loads(match.group(0) if match else content)
                    parsed = InvoiceData.model_validate(parsed_dict)
                    row = parsed.model_dump()
                    row["file_name"] = uploaded_file.name
                    rows.append(row)
                except Exception as e:
                    st.error(f"Failed to read {uploaded_file.name}: {e}")

        if not rows:
            st.warning("No invoice data could be extracted.")
            st.stop()

        st.success(f"Extracted {len(rows)} invoice(s).")
        df = pd.DataFrame(rows)

        total_sum = pd.to_numeric(df["total_amount"], errors="coerce").fillna(0).sum()
        st.metric(label="Total Invoice Amount", value=f"₹{total_sum:,.2f}")

        vendor_query = st.text_input("Filter by vendor name", "")
        if vendor_query.strip():
            df = df[df["vendor_name"].fillna("").str.contains(vendor_query.strip(), case=False, na=False)]

        st.dataframe(df, use_container_width=True)

        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Invoices")

        st.download_button(
            label="Download Invoices Excel",
            data=excel_buffer.getvalue(),
            file_name="invoices.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                        )
        
