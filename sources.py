
import os
import requests
import pandas as pd

APOLLO_URL = (
    "https://api.apollo.io/api/v1/mixed_companies/search"
)

GOV_URL = "https://api.data.gov.in/resource/"


INDUSTRY_SEARCHES = {
    "Solar": [
        "solar energy",
        "solar power",
        "renewable energy"
    ],
    "Education": [
        "schools",
        "universities",
        "education institutions"
    ],
    "Real Estate": [
        "real estate",
        "property development",
        "construction"
    ],
    "Banking Societies": [
        "cooperative banking",
        "credit society",
        "financial services"
    ]
}


def empty_result():
    return pd.DataFrame()


def normalize_company(org, industry, source):
    phone_data = org.get("primary_phone") or {}

    if isinstance(phone_data, dict):
        phone = phone_data.get("number", "")
    else:
        phone = ""

    return {
        "company": org.get("name", ""),
        "industry": industry,
        "location": ", ".join(
            str(x) for x in [
                org.get("city", ""),
                org.get("state", ""),
                org.get("country", "India")
            ] if x
        ),
        "website": (
            org.get("website_url")
            or (
                "https://" + org["primary_domain"]
                if org.get("primary_domain")
                else ""
            )
        ),
        "contact_person": "",
        "email": "",
        "phone": phone,
        "description": org.get("short_description", ""),
        "source": source
    }


def fetch_apollo_companies():
    """
    Search companies using Apollo's official API.

    Requires APOLLO_API_KEY.
    Company search consumes Apollo credits.
    """

    api_key = os.getenv("APOLLO_API_KEY")

    if not api_key:
        print("Apollo API key not configured.")
        return empty_result()

    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": api_key
    }

    all_records = []

    for industry, keywords in INDUSTRY_SEARCHES.items():

        for keyword in keywords:

            payload = {
                "organization_locations": ["India"],
                "q_organization_keyword_tags": [keyword],
                "page": 1,
                "per_page": 25
            }

            try:
                response = requests.post(
                    APOLLO_URL,
                    headers=headers,
                    json=payload,
                    timeout=45
                )

                response.raise_for_status()

                data = response.json()

                organizations = data.get("organizations", [])

                for org in organizations:
                    all_records.append(
                        normalize_company(
                            org,
                            industry,
                            "Apollo"
                        )
                    )

                print(
                    f"Apollo: {industry} / {keyword}: "
                    f"{len(organizations)} records"
                )

            except requests.RequestException as error:
                print(
                    f"Apollo error for {keyword}: {error}"
                )

    if not all_records:
        return empty_result()

    return pd.DataFrame(all_records)


def fetch_government_data():
    """
    Fetch records from a configured data.gov.in resource.

    The resource ID and actual dataset field names must
    be configured using GitHub Actions secrets.
    """

    api_key = os.getenv("DATA_GOV_API_KEY")
    resource_id = os.getenv("DATA_GOV_RESOURCE_ID")

    if not api_key or not resource_id:
        print("Government API not configured.")
        return empty_result()

    url = GOV_URL + resource_id

    params = {
        "api-key": api_key,
        "format": "json",
        "limit": 100
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=45
        )

        response.raise_for_status()

        records = response.json().get("records", [])

        if not records:
            return empty_result()

        df = pd.DataFrame(records)

        field_mapping = {
            "company": os.getenv("GOV_COMPANY_FIELD", ""),
            "industry": os.getenv("GOV_INDUSTRY_FIELD", ""),
            "location": os.getenv("GOV_LOCATION_FIELD", ""),
            "website": os.getenv("GOV_WEBSITE_FIELD", ""),
            "description": os.getenv("GOV_DESCRIPTION_FIELD", "")
        }

        result = pd.DataFrame()

        for target, source_field in field_mapping.items():

            if source_field and source_field in df.columns:
                result[target] = df[source_field].fillna("")
            else:
                result[target] = ""

        for col in [
            "contact_person",
            "email",
            "phone"
        ]:
            result[col] = ""

        result["source"] = "data.gov.in"

        print(
            "Government API records:",
            len(result)
        )

        return result

    except (requests.RequestException, ValueError) as error:
        print("Government API error:", error)
        return empty_result()


def fetch_all_sources():

    results = [
        fetch_apollo_companies(),
        fetch_government_data()
    ]

    available = [
        df for df in results
        if df is not None and not df.empty
    ]

    if not available:
        print("No records received from connected sources.")
        return empty_result()

    combined = pd.concat(
        available,
        ignore_index=True
    )

    combined = combined.drop_duplicates(
        subset=["company", "website"],
        keep="first"
    )

    return combined
