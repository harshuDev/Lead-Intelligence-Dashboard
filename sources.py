
import os
import requests
import pandas as pd


def fetch_government_data():
    """
    India data.gov.in API connector.
    Configure the resource ID and API key
    using environment variables.
    """

    api_key = os.getenv("DATA_GOV_API_KEY")
    resource_id = os.getenv("DATA_GOV_RESOURCE_ID")

    if not api_key or not resource_id:
        return pd.DataFrame()

    url = f"https://api.data.gov.in/resource/{resource_id}"

    try:
        response = requests.get(
            url,
            params={
                "api-key": api_key,
                "format": "json",
                "limit": 100
            },
            timeout=30
        )

        response.raise_for_status()

        records = response.json().get("records", [])

        if not records:
            return pd.DataFrame()

        df = pd.DataFrame(records)

        # Map actual dataset fields to standard fields.
        mapping = {
            "company": os.getenv("GOV_COMPANY_FIELD", ""),
            "industry": os.getenv("GOV_INDUSTRY_FIELD", ""),
            "location": os.getenv("GOV_LOCATION_FIELD", ""),
            "website": os.getenv("GOV_WEBSITE_FIELD", "")
        }

        result = pd.DataFrame()

        for target, source in mapping.items():
            if source and source in df.columns:
                result[target] = df[source]
            else:
                result[target] = ""

        for col in [
            "contact_person", "email", "phone", "description"
        ]:
            result[col] = ""

        result["source"] = "data.gov.in"

        return result

    except requests.RequestException as error:
        print("Government API error:", error)
        return pd.DataFrame()


def fetch_business_api():
    """
    Generic connector for an authorized business listing API.

    Configure an endpoint that returns a JSON array of
    records using the standard lead field names.
    """

    url = os.getenv("BUSINESS_API_URL")
    api_key = os.getenv("BUSINESS_API_KEY")

    if not url:
        return pd.DataFrame()

    try:
        response = requests.get(
            url,
            headers={
                "Authorization": f"Bearer {api_key}"
            } if api_key else {},
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            data = data.get("results", data.get("records", []))

        df = pd.DataFrame(data)

        if df.empty:
            return df

        columns = [
            "company", "industry", "location", "website",
            "contact_person", "email", "phone", "description"
        ]

        for col in columns:
            if col not in df.columns:
                df[col] = ""

        df = df[columns]
        df["source"] = "Business API"

        return df

    except (requests.RequestException, ValueError) as error:
        print("Business API error:", error)
        return pd.DataFrame()


def fetch_all_sources():
    sources = [
        fetch_government_data(),
        fetch_business_api()
    ]

    available = [df for df in sources if not df.empty]

    if not available:
        return pd.DataFrame()

    return pd.concat(available, ignore_index=True)
