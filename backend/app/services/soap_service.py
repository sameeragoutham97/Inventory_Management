"""
SOAP service for Retail Express SaveProducts API integration.

Uses raw HTTP requests with manually constructed SOAP envelopes for maximum
compatibility with non-standard WSDLs.
"""

import logging
import requests
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# SOAP namespaces
SOAP_ENV_NS = "http://schemas.xmlsoap.org/soap/envelope/"
RETAIL_EXPRESS_NS = "http://retailexpress.com.au/"

# SOAP envelope template
SOAP_ENVELOPE_TEMPLATE = """<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ret="http://retailexpress.com.au/">
  <soapenv:Header/>
  <soapenv:Body>
    <ret:SaveProducts>
      <ret:clientId>{client_id}</ret:clientId>
      <ret:productsXml><![CDATA[{products_xml}]]></ret:productsXml>
    </ret:SaveProducts>
  </soapenv:Body>
</soapenv:Envelope>"""


@dataclass
class SoapCredentials:
    """SOAP API credentials for Retail Express."""
    wsdl_url: str
    username: str
    password: str
    client_id: str = ""  # Optional client ID for Retail Express


class RetailExpressClient:
    """
    Client for Retail Express SOAP API.

    Handles SaveProducts operations to create/update products in the inventory system.
    Uses raw HTTP requests for maximum compatibility with non-standard WSDLs.
    """

    def __init__(self, credentials: SoapCredentials):
        """
        Initialize the Retail Express SOAP client.

        Args:
            credentials: SOAP API credentials
        """
        self.credentials = credentials
        self._service_url = None
        self._session = None

    def _get_session(self) -> requests.Session:
        """
        Get or create a requests session with authentication.

        Returns:
            Configured requests.Session
        """
        if self._session is None:
            self._session = requests.Session()
            self._session.auth = (self.credentials.username, self.credentials.password)
            self._session.headers.update({
                'Content-Type': 'text/xml; charset=utf-8',
                'SOAPAction': '"http://retailexpress.com.au/SaveProducts"'
            })
        return self._session

    def _get_service_url(self) -> str:
        """
        Derive the service endpoint URL from the WSDL URL.

        For most SOAP services, the service URL is either:
        1. Specified in the WSDL
        2. The same as the WSDL URL without the ?wsdl suffix
        3. A related endpoint

        Returns:
            Service endpoint URL
        """
        if self._service_url:
            return self._service_url

        wsdl_url = self.credentials.wsdl_url

        # Try to extract service URL from WSDL
        try:
            response = requests.get(wsdl_url, timeout=30)
            response.raise_for_status()

            # Parse WSDL to find service location
            root = ET.fromstring(response.content)

            # Look for soap:address or soap12:address elements
            namespaces = {
                'wsdl': 'http://schemas.xmlsoap.org/wsdl/',
                'soap': 'http://schemas.xmlsoap.org/wsdl/soap/',
                'soap12': 'http://schemas.xmlsoap.org/wsdl/soap12/',
            }

            # Try different XPath patterns to find the service location
            for xpath in [
                './/{http://schemas.xmlsoap.org/wsdl/soap/}address',
                './/{http://schemas.xmlsoap.org/wsdl/soap12/}address',
                './/soap:address',
                './/soap12:address',
            ]:
                try:
                    address_elements = root.findall(xpath, namespaces)
                    if not address_elements:
                        # Try without namespace
                        address_elements = root.findall(xpath.replace('soap:', '').replace('soap12:', ''))

                    for addr in address_elements:
                        location = addr.get('location')
                        if location:
                            logger.info(f"Found service location in WSDL: {location}")
                            self._service_url = location
                            return self._service_url
                except Exception:
                    continue

            # Also try to find it with a more generic approach
            for elem in root.iter():
                location = elem.get('location')
                if location and location.startswith('http'):
                    logger.info(f"Found service location: {location}")
                    self._service_url = location
                    return self._service_url

        except Exception as e:
            logger.warning(f"Could not parse WSDL for service URL: {e}")

        # Fallback: derive URL from WSDL URL
        # Remove ?wsdl or ?WSDL suffix
        service_url = wsdl_url
        for suffix in ['?wsdl', '?WSDL', '.wsdl', '.WSDL']:
            if service_url.endswith(suffix):
                service_url = service_url[:-len(suffix)]
                break

        # If URL ends with /wsdl, remove it
        if service_url.endswith('/wsdl'):
            service_url = service_url[:-5]

        logger.info(f"Using derived service URL: {service_url}")
        self._service_url = service_url
        return self._service_url

    @staticmethod
    def format_currency(value: Optional[float]) -> str:
        """
        Format a float value as currency string ($0.00 format).

        Args:
            value: Float value to format, or None

        Returns:
            Formatted currency string (e.g., "$12.99")
        """
        if value is None:
            return "$0.00"
        return f"${value:.2f}"

    def build_products_xml(
        self,
        matched_items: List[Dict[str, Any]],
        update_prices: bool = False
    ) -> str:
        """
        Build XML string for SaveProducts productsXml parameter.

        Args:
            matched_items: List of matched invoice/inventory items from match_invoice_items_with_inventory
            update_prices: Whether to update BuyPriceEx from invoice unit_price_nzd

        Returns:
            XML string containing Products element with Product children
        """
        # Create Products root element
        products = ET.Element("Products")

        # Track products we've already added (by SupplierSKU) to avoid duplicates
        added_skus = set()

        for item in matched_items:
            inv = item['inventory_item']
            invoice_item = item.get('invoice_item')

            # Skip if we've already added this product
            if inv.SupplierSKU in added_skus:
                continue
            added_skus.add(inv.SupplierSKU)

            # Create Product element
            product = ET.SubElement(products, "Product")

            # ProductId - only for updates (existing products)
            if inv.ProductId:
                product_id_el = ET.SubElement(product, "ProductId")
                product_id_el.text = str(inv.ProductId)

            # ManufacturerSKU
            if inv.ManufacturerSKU:
                mfr_sku_el = ET.SubElement(product, "ManufacturerSKU")
                mfr_sku_el.text = str(inv.ManufacturerSKU)

            # SupplierSKU (required for new products)
            supplier_sku_el = ET.SubElement(product, "SupplierSKU")
            supplier_sku_el.text = str(inv.SupplierSKU) if inv.SupplierSKU else ""

            # ShortDescription (required for new products)
            description_el = ET.SubElement(product, "ShortDescription")
            description_el.text = str(inv.ShortDescription) if inv.ShortDescription else ""

            # BuyPriceEx - use invoice price if update_prices is True, otherwise inventory price
            buy_price_el = ET.SubElement(product, "BuyPriceEx")
            if update_prices and invoice_item and invoice_item.unit_price_nzd is not None:
                buy_price_el.text = self.format_currency(invoice_item.unit_price_nzd)
            else:
                buy_price_el.text = self.format_currency(inv.BuyPriceEx)

            # POSPrice (required for new products)
            pos_price_el = ET.SubElement(product, "POSPrice")
            pos_price_el.text = self.format_currency(inv.POSPrice)

            # ProductType (required for new products)
            product_type_el = ET.SubElement(product, "ProductType")
            product_type_el.text = str(inv.ProductType) if inv.ProductType else ""

            # SupplierCode (required for new products)
            supplier_code_el = ET.SubElement(product, "SupplierCode")
            supplier_code_el.text = str(inv.SupplierCode) if inv.SupplierCode else ""

            # Disabled - default to FALSE (active)
            disabled_el = ET.SubElement(product, "Disabled")
            disabled_el.text = "FALSE"

        # Convert to XML string
        xml_string = ET.tostring(products, encoding='unicode')

        logger.info(f"Built products XML with {len(added_skus)} products")
        return xml_string

    def _build_soap_envelope(self, products_xml: str) -> str:
        """
        Build the complete SOAP envelope for SaveProducts.

        Args:
            products_xml: The products XML content

        Returns:
            Complete SOAP envelope as string
        """
        # Escape any special characters in the products_xml that might break CDATA
        # (CDATA cannot contain the sequence "]]>")
        safe_xml = products_xml.replace("]]>", "]]]]><![CDATA[>")

        return SOAP_ENVELOPE_TEMPLATE.format(
            client_id=self.credentials.client_id or "",
            products_xml=safe_xml
        )

    def save_products(self, products_xml: str) -> Dict[str, Any]:
        """
        Call the SaveProducts SOAP operation.

        Args:
            products_xml: XML string with products data (from build_products_xml)

        Returns:
            Dictionary with operation result:
                - success: bool
                - message: str
                - products_saved: int (on success)
                - response: raw response (on success)
                - error: str (on failure)
        """
        try:
            service_url = self._get_service_url()
            session = self._get_session()

            # Build SOAP envelope
            soap_envelope = self._build_soap_envelope(products_xml)

            logger.info(f"Calling SaveProducts at {service_url}")
            logger.debug(f"SOAP envelope (first 1000 chars): {soap_envelope[:1000]}...")

            # Make the SOAP request
            response = session.post(
                service_url,
                data=soap_envelope.encode('utf-8'),
                timeout=120
            )

            logger.info(f"SaveProducts response status: {response.status_code}")
            logger.debug(f"Response content: {response.text[:1000]}...")

            # Check for HTTP errors
            if response.status_code != 200:
                return {
                    'success': False,
                    'error': f"HTTP {response.status_code}: {response.text[:500]}"
                }

            # Parse response
            result = self._parse_save_response(response.text)

            return {
                'success': True,
                'message': 'Products saved successfully',
                'response': response.text,
                **result
            }

        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': 'Request timed out. The server took too long to respond.'
            }
        except requests.exceptions.ConnectionError as e:
            return {
                'success': False,
                'error': f'Connection error: {str(e)}'
            }
        except Exception as e:
            logger.error(f"SaveProducts operation failed: {str(e)}")
            return {
                'success': False,
                'error': f"SOAP operation failed: {str(e)}"
            }

    def _parse_save_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse the SaveProducts response to extract counts.

        Args:
            response_text: Raw SOAP response XML

        Returns:
            Dictionary with counts (products_created, products_updated, errors)
        """
        result = {
            'products_created': 0,
            'products_updated': 0,
            'errors': []
        }

        try:
            root = ET.fromstring(response_text)

            # Check for SOAP Fault
            fault = root.find('.//{http://schemas.xmlsoap.org/soap/envelope/}Fault')
            if fault is not None:
                fault_string = fault.find('faultstring')
                if fault_string is not None and fault_string.text:
                    result['errors'].append(fault_string.text)
                return result

            # Look for SaveProductsResult or similar response elements
            # The actual element names depend on the Retail Express API response format
            for elem in root.iter():
                tag_lower = elem.tag.lower().split('}')[-1]  # Remove namespace

                if 'created' in tag_lower and elem.text:
                    try:
                        result['products_created'] = int(elem.text)
                    except ValueError:
                        pass

                if 'updated' in tag_lower and elem.text:
                    try:
                        result['products_updated'] = int(elem.text)
                    except ValueError:
                        pass

                if 'error' in tag_lower and elem.text:
                    result['errors'].append(elem.text)

            # Also try to find result in common response patterns
            result_elem = root.find('.//{http://retailexpress.com.au/}SaveProductsResult')
            if result_elem is not None and result_elem.text:
                # Try to parse the result text
                try:
                    inner_root = ET.fromstring(result_elem.text)
                    created_el = inner_root.find('.//Created')
                    if created_el is not None and created_el.text:
                        result['products_created'] = int(created_el.text)
                    updated_el = inner_root.find('.//Updated')
                    if updated_el is not None and updated_el.text:
                        result['products_updated'] = int(updated_el.text)
                except (ET.ParseError, ValueError):
                    pass

        except ET.ParseError as e:
            logger.warning(f"Could not parse SOAP response as XML: {e}")
        except Exception as e:
            logger.warning(f"Could not parse save response details: {str(e)}")

        return result

    def test_connection(self) -> Dict[str, Any]:
        """
        Test the SOAP connection and credentials.

        Returns:
            Dictionary with connection test result
        """
        try:
            # First, verify we can fetch the WSDL
            wsdl_url = self.credentials.wsdl_url
            logger.info(f"Testing connection to WSDL: {wsdl_url}")

            response = requests.get(wsdl_url, timeout=30)
            response.raise_for_status()

            # Verify it's a valid WSDL (contains expected elements)
            content = response.text
            if '<wsdl:' not in content and '<definitions' not in content and 'wsdl' not in content.lower():
                return {
                    'success': False,
                    'error': 'URL does not appear to be a valid WSDL. Response does not contain WSDL elements.'
                }

            # Try to get the service URL
            service_url = self._get_service_url()

            # Test authentication by making a minimal request
            session = self._get_session()

            # Send a minimal/empty SOAP request to test auth
            test_envelope = """<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ret="http://retailexpress.com.au/">
  <soapenv:Header/>
  <soapenv:Body>
    <ret:SaveProducts>
      <ret:clientId></ret:clientId>
      <ret:productsXml><![CDATA[<Products></Products>]]></ret:productsXml>
    </ret:SaveProducts>
  </soapenv:Body>
</soapenv:Envelope>"""

            test_response = session.post(
                service_url,
                data=test_envelope.encode('utf-8'),
                timeout=30
            )

            # 200 = success, 500 might be a SOAP fault but connection works
            # 401/403 = auth failed
            if test_response.status_code in [401, 403]:
                return {
                    'success': False,
                    'error': f'Authentication failed (HTTP {test_response.status_code}). Check username and password.'
                }

            # Check for auth-related SOAP faults
            if 'unauthorized' in test_response.text.lower() or 'authentication' in test_response.text.lower():
                return {
                    'success': False,
                    'error': 'Authentication failed. Check username and password.'
                }

            return {
                'success': True,
                'message': f'Successfully connected to SOAP service at {service_url}',
                'wsdl_url': wsdl_url,
                'service_url': service_url
            }

        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': 'Connection timed out. The server took too long to respond.'
            }
        except requests.exceptions.ConnectionError as e:
            return {
                'success': False,
                'error': f'Could not connect to server: {str(e)}'
            }
        except requests.exceptions.HTTPError as e:
            return {
                'success': False,
                'error': f'HTTP error: {str(e)}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Connection test failed: {str(e)}'
            }


def send_products_to_retail_express(
    credentials: SoapCredentials,
    matched_items: List[Dict[str, Any]],
    update_prices: bool = False
) -> Dict[str, Any]:
    """
    High-level function to send products to Retail Express via SOAP API.

    Args:
        credentials: SOAP API credentials
        matched_items: List of matched invoice/inventory items
        update_prices: Whether to update prices from invoices

    Returns:
        Operation result dictionary
    """
    if not matched_items:
        return {
            'success': False,
            'error': 'No items to send'
        }

    try:
        # Create client
        client = RetailExpressClient(credentials)

        # Build products XML
        products_xml = client.build_products_xml(matched_items, update_prices)

        # Send to API
        result = client.save_products(products_xml)

        result['products_sent'] = len(set(
            item['inventory_item'].SupplierSKU
            for item in matched_items
            if item.get('inventory_item') and item['inventory_item'].SupplierSKU
        ))

        return result

    except Exception as e:
        logger.error(f"Failed to send products to Retail Express: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }
