import base64
import io
import json
import re
import requests
import pandas as pd
import streamlit as st
from pydantic import BaseModel, Field


class InvoiceData(BaseModel):
    vendor_name: str = Field(description="Name of the vendor or shop")[span_1](start_span)[span_1](end_span)
    invoice_number: str = Field(description="Invoice or bill number")[span_2](start_span)[span_2](end_span)
    invoice_date: str = Field(description="Date on the invoice")[span_3](start_span)[span_3](end_span)
    gstin: str = Field(description="Vendor GSTIN if present, else empty string")[span_4](start_span)[span_4](end_span)
    total_amount: float = Field(description="Total invoice amount as a number")[span_5](start_span)[span_5](end_span)


st.set_page_config(page_title="Bill to Excel AI", layout="wide")[span_6](start_span)[span_6](end_span)
st.title("Invoice to Excel AI Extractor")[span_7](start_span)[span_7](end_span)

uploaded_files = st.file_uploader(
    "Upload invoice images or PDFs",
    type=["png", "jpg", "jpeg", "pdf"],
    accept_multiple_files=True,
)[span_8](start_span)[span_8](end_span)

if uploaded_files and st.button("Extract Invoices"):[span_9](start_span)[span_9](end_span)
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
            st.warning("No invoice data could be extracted.")[span_10](start_span)[span_10](end_span)
            st.stop()[span_11](start_span)[span_11](end_span)

        st.success(f"Extracted {len(rows)} invoice(s).")[span_12](start_span)[span_12](end_span)
        df = pd.DataFrame(rows)[span_13](start_span)[span_13](end_span)

        total_sum = pd.to_numeric(df["total_amount"], errors="coerce").fillna(0).sum()[span_14](start_span)[span_14](end_span)
        st.metric(label="Total Invoice Amount", value=f"₹{total_sum:,.2f}")[span_15](start_span)[span_15](end_span)

        vendor_query = st.text_input("Filter by vendor name", "")[span_16](start_span)[span_16](end_span)
        if vendor_query.strip():
            df = df[df["vendor_name"].fillna("").str.contains(vendor_query.strip(), case=False, na=False)][span_17](start_span)[span_17](end_span)

        st.dataframe(df, use_container_width=True)[span_18](start_span)[span_18](end_span)

        excel_buffer = io.BytesIO()[span_19](start_span)[span_19](end_span)
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Invoices")[span_20](start_span)[span_20](end_span)

        st.download_button(
            label="Download Invoices Excel",
            data=excel_buffer.getvalue(),
            file_name="invoices.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )[span_21](start_span)[span_21](end_span)
                                          
