import json
import re
from parsel import Selector


def _left_offset(style: str) -> float | None:
    if not style:
        return None
    match = re.search(r"left\s*:\s*(-?[\d.]+)pt", style)
    return float(match.group(1)) if match else None


def _clean_text(selector_list) -> str:
    return "".join(selector_list.getall()).strip()


def extract_nutrition_table(html: str) -> dict:
    sel = Selector(text=html)

    header_spans = sel.xpath(
        '//div[contains(@style, "clip:rect")]'
        "/div/span[contains(@class, 'awtext001')]"
        '[contains(@style, "color:#747474")]'
        "[not(contains(ancestor::div[3]/@style, 'top:'))]"
    )

    headers = []  # list of (x_offset, header_text)
    for span in header_spans:
        cell_style = span.xpath("ancestor::div[2]/@style").get("")
        left = _left_offset(cell_style)
        text = _clean_text(span.xpath(".//text()"))
        if left is not None and text:
            headers.append((left, text))

    headers = sorted(set(headers), key=lambda pair: pair[0])
    header_lefts = [left for left, _ in headers]
    header_by_left = dict(headers)

    if not headers:
        raise ValueError(
            "Could not find any nutrition table headers in the HTML."
        )

    row_divs = sel.xpath(
        '//div[starts-with(normalize-space(@style), "top:")]'
        "[.//span[contains(@class, 'awtext002')]]"
    )

    nutrition_data = {}

    for row in row_divs:
        label_span = row.xpath(".//span[contains(@class, 'awtext002')]")[0]
        label = _clean_text(label_span.xpath(".//text()"))

        label = label.lstrip("-").strip()
        if not label:
            continue

        value_spans = row.xpath(".//span[contains(@class, 'awtext001')]")
        row_values = {}

        for value_span in value_spans:
            cell_style = value_span.xpath("ancestor::div[2]/@style").get("")
            left = _left_offset(cell_style)
            value_text = _clean_text(value_span.xpath(".//text()"))

            if left is None:
                continue

            # Match this value to the closest header column by x-position.
            nearest_left = min(header_lefts, key=lambda h: abs(h - left))
            if abs(nearest_left - left) < 1.0:  # tolerance in points
                column_name = header_by_left[nearest_left]

                if not value_text or value_text == "-":
                    row_values[column_name] = "NA"
                else:
                    row_values[column_name] = value_text

        if row_values:
            nutrition_data[label] = row_values

    return nutrition_data


if __name__ == "__main__":
    INPUT_HTML_PATH = r"C:\Users\aryan.patil\Desktop\Web Scraping\maggi_XPATH\MAGGI® Special Masala, 2-Minute Spicy Maggi Masala Noodles.html"
    OUTPUT_JSON_PATH = r"C:\Users\aryan.patil\Desktop\Web Scraping\maggi_XPATH\maggi_output.json"

    with open(INPUT_HTML_PATH, encoding="utf-8-sig") as f:
        html_content = f.read()

    data = extract_nutrition_table(html_content)

    with open(OUTPUT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"Data successfully extracted and saved to: {OUTPUT_JSON_PATH}")