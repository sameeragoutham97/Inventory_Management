from docstrange import Schema

invoice_schema_dict = {
    "invoice": {
        "company": {"name": {"type": "string"}},
        "order_details": {
            "order_reference": {"type": "string"},
            "order_no": {"type": "number"},
            "order_date": {"type": "string", "format": "date"},
            "invoice_date": {"type": "string", "format": "date"},
            "tax_invoice_no": {"type": "number"}
        },
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "article": {"type": "number"},
                    "ean": {"type": "number"},
                    "description": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit_price_nzd": {"type": "number"},
                    "net_amount_nzd": {"type": "number"}
                },
                "required": ["article", "description", "quantity", "unit_price_nzd", "net_amount_nzd"]
            }
        },
        "totals": {
            "type": "object",
            "properties": {
                "amount_excl_gst": {"type": "number"},
                "gst_rate": {"type": "number"},
                "gst_amount": {"type": "number"},
                "amount_incl_gst": {"type": "number"}
            }
        },
        "payment_terms": {
            "type": "object",
            "properties": {"due_date": {"type": "string", "format": "date"}}
        }
    }
}

invoice_schema = Schema(invoice_schema_dict)
