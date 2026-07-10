from .models import CompanySettings


def company_branding(request):
    """
    Makes company branding available in every template automatically,
    without every view needing to fetch and pass it manually.
    """
    return {
        "company_settings": CompanySettings.get_solo(),
    }