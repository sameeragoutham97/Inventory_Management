from services.pdf_extracts import *

def handle_pdf_upload(file_path):
    invoice_content = extract_invoice_data(file_path)
    # You can return it directly or process further
    return invoice_content
