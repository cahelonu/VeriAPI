#looks at an ApiResult's content type and body, and fills in result.body_format ("json", "xml" or "text") and result.parsed_body.

from __future__ import annotations

import json
import xml.dom.minidom
import xml.etree.ElementTree as ET

from .models import ApiResult

def _looks_like_json(text: str) -> bool:
    return text.lstrip()[:1] in ("{", "[")

def _looks_like_xml(text: str) -> bool:
    return text.lstrip().startswith("<") and not text.lstrip().lower().startswith("<!doctype html")

def parse_json(text: str):
    #decode JSON text. Raises ValueError when it is not valid JSON.
    return json.loads(text)

def parse_xml(text: str) -> str:
    #validate XML and return it. Raises ValueError when it is not well-formed XML.
    try:
        ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"invalid XML: {exc}") from None
    pretty = xml.dom.minidom.parseString(text).toprettyxml(indent="  ")
    return "\n".join(line for line in pretty.splitlines() if line.strip())

def parse_result(result: ApiResult) -> ApiResult:
    #fill in result.body_format and result.parsed_body based on the content type and body text
    text = result.raw_body or ""
    content_type = result.content_type.lower()

    if result.error is not None or not text.strip():
        result.body_format = "text"
        result.parsed_body = text
        return result

    wants_json = "json" in content_type or (not content_type and _looks_like_json(text))
    wants_xml = "xml" in content_type or (not content_type and _looks_like_xml(text))

    if wants_json:
        try:
            result.parsed_body = parse_json(text)
            result.body_format = "json"
            return result
        except ValueError:
            result.warnings.append("the server said JSON, but the body is not valid JSON")
    elif wants_xml:
        try:
            result.parsed_body = parse_xml(text)
            result.body_format = "xml"
            return result
        except ValueError:
            result.warnings.append("the server said XML, but the body is not valid XML")

    result.body_format = "text"
    result.parsed_body = text
    return result