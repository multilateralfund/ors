"""
The fund-wide metric declarations, and what each one is.

Every ``compute`` takes the request's :class:`MetricContext` and returns a
value, or ``None`` when there is nothing behind the figure.
"""

# pylint: disable=C0302,R1728

import math
from functools import partial
from typing import Any

from constance import config

from core.api.dashboard_metrics import classify
from core.api.dashboard_metrics.classify import HCFC, HFC, ODS, OTHER_ODS
from core.api.dashboard_metrics.context import MetricContext
from core.api.dashboard_metrics.primitives import (
    count_project_grains,
    funds_pair,
    format_number,
    grouped,
    phase_out,
    totals,
    project_counts,
)
from core.api.dashboard_metrics.registry import (
    Disposition,
    Kind,
    Metric,
    Unit,
    index_metrics,
)

COMPLETED_STATUS_CODES = ("COM", "FIN")
ONGOING_STATUS_CODES = ("ONG",)

# The ODS funding figure is about phase-out, so the money keeping an ozone unit
# open is left out of it. Preparation stays in: the client's published figure
# counts it.
ODS_FUNDING_EXCLUDED_TYPE_CODES = ("INS",)

# The portfolio headline is quoted to the nearest thousand, rounded down.
PORTFOLIO_ROUNDING = 1000


def static(value: Any):
    """A figure MLF supplies rather than one the database holds."""
    return lambda _context: value


def manual(
    key: str,
    use_format_number: bool = False,
    currency: str = "",
    decimals: int = 0,
    keep_zeros: bool = False,
):
    """A figure an administrator types in in constance, unavailable until someone does.

    A plain number is formatted like the computed figures; ``keep_zeros``
    shows every one of its ``decimals`` places (0.70 rather than 0.7). Anything else
    ("2.5 TN", "25.3 - 56.7 CO2 EQ GT", "0.4-0.9 $") is shown as typed.
    """

    def read(_context: MetricContext) -> float | str | None:
        value = str(getattr(config, key, None) or "").strip()
        if not value:
            return None
        try:
            result = float(value)
        except ValueError:
            return value
        if use_format_number:
            return format_number(result, decimals, currency, keep_zeros=keep_zeros)
        return result

    return read


def _project_type_code(row) -> str | None:
    project_type = row.project.project_type
    return project_type.code if project_type else None


def ods_phased_out(
    context: MetricContext, family: str = ODS, use_format_number: bool = True
) -> float:
    """Ozone-depleting substances removed, consumption and production together.

    Only ozone-depleting substances carry ODP, so the ODS figure also takes the
    projects no family could be read for (legacy rows naming a substance as
    free text, e.g. "CFC" on institutional strengthening projects).
    """
    rows = context.with_family(family)
    if family == ODS:
        rows += context.with_family(None)
    result = phase_out(rows, "total_phase_out_odp_tonnes")
    if use_format_number:
        result = format_number(result)
    return result


def hfc_phased_out(
    context: MetricContext, family: str = HFC, use_format_number: bool = True
) -> float:
    """Hydrofluorocarbons removed, in CO2 tonnes"""
    result = phase_out(context.with_family(family), "total_phase_out_co2_tonnes")
    if use_format_number:
        result = format_number(result, 0, "")
    return result


def funds_approved(context: MetricContext) -> float:
    """Funds approved of all the projects"""
    funds = funds_pair(context.projects)
    funds["funds_plus_psc"] = format_number(funds["funds_plus_psc"])
    return funds


def ods_funding_approved(context: MetricContext) -> float:
    """What the phase-out of ozone-depleting substances was funded at."""
    rows = [
        row
        for row in context.with_family(ODS)
        if _project_type_code(row) not in ODS_FUNDING_EXCLUDED_TYPE_CODES
    ]
    return format_number(funds_pair(rows)["funds_plus_psc"], 0, "$")


def hfc_funding_approved(context: MetricContext) -> float:
    """What the phase-down of hydrofluorocarbons was funded at."""
    return format_number(funds_pair(context.with_family(HFC))["funds_plus_psc"], 0, "$")


def grant_funding_pledged(context: MetricContext) -> float | None:
    """Everything contributors have pledged to the Fund since it began."""
    return None if context.pledged is None else format_number(context.pledged, 0, "$")


def funds_for(context: MetricContext, *status_codes: str) -> float:
    """Approved funding, including support costs, for one set of statuses."""
    return funds_pair(context.with_status(*status_codes))["funds_plus_psc"]


def count_for(context: MetricContext, *status_codes: str) -> int:
    """How many projects are in one set of statuses."""
    return format_number(
        count_project_grains(context.with_status(*status_codes))["projects_by_code"]
    )


def portfolio_projects(context: MetricContext, use_format_number: bool = True) -> int:
    """Every project the Fund has approved."""
    return count_project_grains(context.projects, use_format_number)["projects_by_code"]


def portfolio_projects_rounded(context: MetricContext) -> int:
    """The portfolio headline: the total, rounded down to the nearest thousand.

    Render it with a trailing ``+`` - it is deliberately an understatement.
    """
    return format_number(
        math.floor(portfolio_projects(context, False) / PORTFOLIO_ROUNDING)
        * PORTFOLIO_ROUNDING
    )


def by_agency(context: MetricContext) -> list[dict[str, Any]]:
    """Delivery split across the agencies that implement the Fund's projects."""
    return _prepare_vertical_bar_structure(classify.agency_rollup(context.projects))


def by_region(context: MetricContext) -> list[dict[str, Any]]:
    """Delivery split across the regions the portfolio is spread over.

    Every in-scope project lands in exactly one row, so the table sums to the
    fund. A project naming a region rather than one of its countries - Global
    among them - is charted under that region.
    """
    results_to_dict = {}
    result = grouped(
        context.projects, lambda row: classify.region_bucket(row.project.country)
    )
    disbursed = (
        context.disbursement.disbursed_by_region() if context.disbursement else {}
    )
    for entry in result:
        entry["funds_disbursed"] = (
            format_number(disbursed[entry["group"]], 0, "$")
            if entry["group"] in disbursed
            else None
        )
        entry["funds_plus_psc"] = format_number(entry["funds_plus_psc"], 0, "$")
        entry["projects_by_code"] = format_number(entry["projects_by_code"])
        entry["projects_by_metacode"] = format_number(entry["projects_by_metacode"])
        results_to_dict[_region_key(entry["group"])] = entry
    return results_to_dict


def _region_key(group: str) -> str:
    """The API key of a region, e.g. "Region: Africa" -> "region_africa"."""
    return group.lower().replace(":", "").replace(" ", "_")


def _prepare_horizontal_bar_structure(
    data: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return {
        "type": "bar_horizontal",
        "title": "Baseline consumption phased out by substance (%)",
        "subtitle": None,
        "categories": [
            "Hydrofluorocarbons (HFCs)",
            "Hydrochlorofluorocarbons (HCFCs)",
            "Methyl Bromide",
            "Methyl Chloroform",
            "Chlorofluorocarbons (CFCs)",
            "Carbon Tetrachloride (CTC)",
            "Halons",
        ],
        "series": [
            {
                "name": "Hydrofluorocarbons (HFCs)",
                "unit": "CO₂-eq t",
                "color": "var(--deep-teal)",
                "data": [data[1]["value"]],
            },
            {
                "name": "Hydrochlorofluorocarbons (HCFCs)",
                "unit": "ODP t",
                "color": "var(--mlf-blue)",
                "data": [data[2]["value"]],
            },
            {
                "name": "Methyl Bromide",
                "unit": "ODP t",
                "color": "var(--mlf-blue)",
                "data": [data[0]["value"]],
            },
            {
                "name": "Methyl Chloroform",
                "unit": "ODP t",
                "color": "var(--mlf-blue)",
                "data": [data[0]["value"]],
            },
            {
                "name": "Chlorofluorocarbons (CFCs)",
                "unit": "ODP t",
                "color": "var(--mlf-blue)",
                "data": [data[0]["value"]],
            },
            {
                "name": "Carbon Tetrachloride (CTC)",
                "unit": "ODP t",
                "color": "var(--mlf-blue)",
                "data": [data[0]["value"]],
            },
            {
                "name": "Halons",
                "unit": "ODP t",
                "color": "var(--mlf-blue)",
                "data": [data[0]["value"]],
            },
        ],
        "meta": {"unit": "%"},
    }


def _prepare_vertical_bar_structure(
    data: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return {
        "type": "bar_vertical",
        "title": "Projects and funds per agency",
        "subtitle": None,
        "categories": [entry["group"] for entry in data],
        "series": [
            {
                "name": "Number of projects",
                "color": "var(--deep-teal-tint)",
                "data": [format_number(entry["projects_by_code"]) for entry in data],
            },
            {
                "name": "Funds approved",
                "color": "var(--data-purple)",
                "data": [
                    format_number(entry["funds_plus_psc"], 0, "$") for entry in data
                ],
            },
        ],
        "meta": {"currency": "USD"},
    }


NOT_CLASSIFIED = "not_classified"

# The component each LVC status is reported under. Keyed on what
# ``classify.lvc_status`` returns, so the fund split and the country page's
# stated classification can never drift apart.
LVC_COMPONENTS = {
    classify.LVC: "lvc",
    classify.NON_LVC: "non_lvc",
    None: NOT_CLASSIFIED,
}


def _lvc_bucket(row) -> str:
    """The component a project's funding is reported under."""
    return LVC_COMPONENTS[classify.lvc_status(row.project.country)]


def funds_lvc_split(
    context: MetricContext, use_format_number: bool = True
) -> dict[str, Any]:
    """Funding split by LVC classification.

    ``not_classified`` is a named component rather than a silent remainder.
    """
    results = {
        component: funds_pair(
            context.where(lambda row, name=component: _lvc_bucket(row) == name),
            use_format_number,
        )
        for component in LVC_COMPONENTS.values()
    }
    return results


def funds_disbursed_lvc_split(context: MetricContext) -> dict[str, Any] | None:
    """Disbursement split by LVC classification."""
    if context.disbursement is None:
        return None
    reported = context.disbursement.disbursed_grouped(
        lambda record: LVC_COMPONENTS[classify.lvc_status(record.project.country)]
    )
    empty = {"all_time": 0.0, "active_cycle": 0.0}
    return {
        component: reported.get(component, empty)
        for component in LVC_COMPONENTS.values()
    }


OTHER_ODS_PCT_PHASED_OUT = 100.0


def baseline_rows(_context: MetricContext) -> list[dict[str, Any]]:
    """The baseline table's three rows, in chart order.

    HFC and HCFC are calculated using a defined baseline in the Constance model.
    The total approved phase out is the sum of either total_phase_out_odp_tonnes or
    total_phase_out_co2_tonnes values from all the projects in the intended family.
    """
    hfc_projects = _context.with_family_detail(HFC)
    hcfc_projects = _context.with_family_detail(HCFC)
    apr_hfc = _context.apr_where([p.project.id for p in hfc_projects])
    apr_hcfc = _context.apr_where([p.project.id for p in hcfc_projects])
    hcfc_baseline = float(getattr(config, "HCFC_BASELINE", 0))
    hfc_baseline = float(getattr(config, "HFC_BASELINE", 0))
    co2_tonnes_hfc = sum(
        [
            sum(
                [
                    entry.consumption_phased_out_co2 or 0,
                    entry.production_phased_out_co2 or 0,
                ]
            )
            for entry in getattr(apr_hfc, "records", [])
        ],
        0,
    )
    ods_hcfc = sum(
        [
            sum(
                [
                    entry.consumption_phased_out_odp or 0,
                    entry.production_phased_out_odp or 0,
                ]
            )
            for entry in getattr(apr_hcfc, "records", [])
        ],
        0,
    )
    return [
        {"group": OTHER_ODS, "value": OTHER_ODS_PCT_PHASED_OUT},
        {
            "group": HFC,
            "value": (
                round((co2_tonnes_hfc / hfc_baseline) * 100, 2)
                if co2_tonnes_hfc
                else None
            ),
        },
        {
            "group": HCFC,
            "value": round((ods_hcfc / hcfc_baseline) * 100, 2) if ods_hcfc else None,
        },
    ]


def baseline_phased_out_by_substance(_context: MetricContext) -> list[dict[str, Any]]:
    """Percentage of baseline consumption phased out, per substance family."""
    return _prepare_horizontal_bar_structure(baseline_rows(_context))


def theme(context: MetricContext, name: str) -> dict[str, Any]:
    """One funding theme's share of the portfolio."""
    projects = context.where(lambda row: row.theme == name)
    result = totals(projects)
    disbursed = context.disbursement_where([p.project.id for p in projects])
    result["funds_disbursed"] = format_number(
        disbursed.funds_disbursed()["all_time"], 0, "$"
    )
    result["funds_plus_psc"] = format_number(result["funds_plus_psc"], 0, "$")
    result["projects_by_code"] = format_number(result["projects_by_code"])
    result["projects_by_metacode"] = format_number(result["projects_by_metacode"])
    return result


def theme_count(context: MetricContext, name: str) -> dict[str, Any]:
    """One funding theme's share of the portfolio."""
    value = project_counts(context.where(lambda row: row.theme == name))
    return format_number(value["projects_by_code"])


def theme_funds_approved(context: MetricContext, name: str) -> dict[str, Any]:
    """One funding theme's share of the portfolio."""
    value = funds_pair(context.where(lambda row: row.theme == name))
    return format_number(value["funds_plus_psc"], 0, "$")


def theme_funds_disbursed(context: MetricContext, name: str) -> dict[str, Any]:
    """One funding theme's share of the portfolio."""
    projects = context.where(lambda row: row.theme == name)
    disbursed = context.disbursement_where([p.project.id for p in projects])
    return format_number(disbursed.funds_disbursed()["all_time"], 0, "$")


def sector(context: MetricContext, bucket: str) -> dict[str, Any]:
    """One sector's share of the portfolio, and what has been paid out against it."""
    value = totals(context.where(lambda row: row.sector_bucket == bucket))
    disbursed = (
        classify.disbursed_by_bucket(context.disbursement.disbursed_by_sector_code())
        if context.disbursement
        else {}
    )
    value["funds_disbursed"] = (
        format_number(disbursed[bucket], 0, "$") if bucket in disbursed else None
    )
    value["funds_plus_psc"] = format_number(value["funds_plus_psc"], 0, "$")
    value["projects_by_code"] = format_number(value["projects_by_code"])
    value["projects_by_metacode"] = format_number(value["projects_by_metacode"])
    return value


def sector_count(context: MetricContext, bucket: str) -> dict[str, Any]:
    """Number of projects for the given sector"""
    value = project_counts(context.where(lambda row: row.sector_bucket == bucket))
    return format_number(value["projects_by_code"])


def sector_funds_approved(context: MetricContext, bucket: str) -> dict[str, Any]:
    """One sector's share of the portfolio, and what has been paid out against it."""
    value = funds_pair(context.where(lambda row: row.sector_bucket == bucket))
    return format_number(value["funds_plus_psc"], 0, "$")


def sector_funds_disbursed(context: MetricContext, bucket: str) -> dict[str, Any]:
    """One sector's share of the portfolio, and what has been paid out against it."""
    disbursed = (
        classify.disbursed_by_bucket(context.disbursement.disbursed_by_sector_code())
        if context.disbursement
        else {}
    )
    return format_number(disbursed.get(bucket, 0), 0, "$")


def funds_disbursed(context: MetricContext) -> dict[str, float] | None:
    """What has actually been paid out, in total and within the current cycle."""
    result = context.disbursement.funds_disbursed() if context.disbursement else None
    if result:
        result["all_time"] = format_number(result["all_time"])
        result["active_cycle"] = format_number(result["active_cycle"])
    return result


# Colours for a slice with none of its own (a category added later), in order
DONUT_RESERVE_COLORS = (
    "var(--data-blue-300)",
    "var(--data-purple-shade-1)",
    "var(--data-orange-shade)",
)


def _donut(
    label: str,
    amounts: dict[str, float],
    slices: tuple[tuple[str, str, str], ...],
) -> dict[str, Any]:
    """
    One donut of US$ amounts, totalled over all its slices.

    `slices` are the known (key, name, colour) in drawing order, a known key
    without an amount is a zero slice. An amount with a key that isn't known is
    drawn after them, named by its key, with the next reserve colour.
    """
    known = {key for key, _, _ in slices}
    extra = [key for key in amounts if key not in known]
    all_slices = list(slices) + [
        (key, key, DONUT_RESERVE_COLORS[index % len(DONUT_RESERVE_COLORS)])
        for index, key in enumerate(extra)
    ]
    return {
        "label": label,
        "total": format_number(sum(amounts.values()), 0, "$"),
        "series": [
            {
                "key": key,
                "name": name,
                "value": amounts.get(key, 0.0),
                "displayValue": format_number(amounts.get(key, 0.0), 0, "$"),
                "color": color,
            }
            for key, name, color in all_slices
        ],
    }


# The donut's slices, in drawing order. Not classified is a slice of its own so
# that each donut's total is the whole portfolio, the same figure the portfolio
# page quotes, rather than only the countries with an LVC status.
LVC_DONUT_SLICES = (
    ("lvc", "Low-Volume Consuming (LVC) countries", "var(--deep-teal)"),
    ("non_lvc", "Non-LVC countries", "var(--data-purple)"),
    (NOT_CLASSIFIED, "Not classified", "#F2F2F2"),
)


def _lvc_donut(label: str, amounts: dict[str, float]) -> dict[str, Any]:
    """One donut: a slice per LVC component, totalled over all of them."""
    return _donut(label, amounts, LVC_DONUT_SLICES)


# By the by_region keys, in drawing order. Global is drawn as "Other".
REGION_DONUT_SLICES = (
    ("region_asia_and_the_pacific", "Asia and the Pacific", "#006C9A"),
    (
        "region_latin_america_and_the_caribbean",
        "Latin America and the Caribbean",
        "var(--mlf-blue)",
    ),
    ("region_africa", "Africa", "var(--data-orange)"),
    ("region_europe_and_central_asia", "Europe and Central Asia", "var(--data-purple)"),
    ("global", "Other", "var(--highlighter-yellow)"),
)


def regional_network_donut(context: MetricContext) -> dict[str, Any]:
    """
    Funds approved including PSC by region, the same figures as
    by_region.<region>.funds_plus_psc (projects with no region are left out
    there too).
    """
    amounts = {
        _region_key(entry["group"]): entry["funds_plus_psc"]
        for entry in grouped(
            context.projects, lambda row: classify.region_bucket(row.project.country)
        )
    }
    return {
        "type": "donut",
        "title": "Regional network",
        "subtitle": None,
        "donuts": [_donut("Funds approved", amounts, REGION_DONUT_SLICES)],
        "meta": {"currency": "USD"},
    }


# By the theme_<theme> metric keys, in drawing order
THEME_DONUT_SLICES = (
    ("theme_consumption", classify.THEME_CONSUMPTION, "#006C9A"),
    ("theme_production", classify.THEME_PRODUCTION, "var(--mlf-blue)"),
    ("theme_ee", classify.THEME_ENERGY_EFFICIENCY, "var(--data-orange)"),
    ("theme_disposal", classify.THEME_DISPOSAL, "var(--data-purple)"),
    ("theme_hfc23", classify.THEME_HFC23, "var(--highlighter-yellow)"),
    (
        "theme_is",
        classify.THEME_INSTITUTIONAL_STRENGTHENING,
        "var(--data-orange-tint-1)",
    ),
)


def theme_donut(context: MetricContext) -> dict[str, Any]:
    """
    Funds approved by theme, the same figures as theme_<theme>_funds_approved
    (these include PSC).
    """
    amounts = {
        key: funds_pair(context.where(lambda row, name=name: row.theme == name))[
            "funds_plus_psc"
        ]
        for key, name, _ in THEME_DONUT_SLICES
    }
    return {
        "type": "donut",
        "title": "By theme",
        "subtitle": None,
        "donuts": [_donut("Funds approved", amounts, THEME_DONUT_SLICES)],
        "meta": {"currency": "USD"},
    }


def funds_approved_funds_disbursed_lvc_split(
    context: MetricContext,
) -> dict[str, Any]:
    """Funds approved and funds disbursed, each split by LVC classification."""
    approved = funds_lvc_split(context, False)
    disbursed = funds_disbursed_lvc_split(context) or {}
    return {
        "type": "donut",
        "title": None,
        "subtitle": None,
        "donuts": [
            _lvc_donut(
                "Funds approved",
                {
                    component: approved[component]["funds_plus_psc"]
                    for component, _, _ in LVC_DONUT_SLICES
                },
            ),
            _lvc_donut(
                "Funds disbursed",
                {
                    component: disbursed.get(component, {}).get("all_time", 0.0)
                    for component, _, _ in LVC_DONUT_SLICES
                },
            ),
        ],
        "meta": {"currency": "USD"},
    }


def investment_timeline(context: MetricContext) -> dict[str, float | int | None] | None:
    """How long an investment project takes to start spending, and to finish."""
    if context.apr is None:
        return None
    records = context.apr.investment()
    return {
        "months_to_first_disbursement": context.apr.months_to_first_disbursement(
            records
        ),
        "months_to_completion": context.apr.months_to_completion(records),
    }


def non_investment_timeline(
    context: MetricContext,
) -> dict[str, float | int | None] | None:
    """How long an non-investment project takes to start spending, and to finish."""
    if context.apr is None:
        return None
    records = context.apr.non_investment()
    return {
        "months_to_first_disbursement": context.apr.months_to_first_disbursement(
            records
        ),
        "months_to_completion": context.apr.months_to_completion(records),
    }


def inv_months_first_disb(context: MetricContext) -> float | None:
    """Months from approving an investment project to its first disbursement."""
    if context.apr is None:
        return None
    return context.apr.months_to_first_disbursement(context.apr.investment())


def inv_months_completion(context: MetricContext) -> float | None:
    """Months from approving an investment project to completing it."""
    if context.apr is None:
        return None
    return context.apr.months_to_completion(context.apr.investment())


def noninv_months_first_disb(context: MetricContext) -> float | None:
    """The same first-disbursement wait, for everything that is not investment."""
    if context.apr is None:
        return None
    return context.apr.months_to_first_disbursement(context.apr.non_investment())


def noninv_first_disbursement_scope(context: MetricContext) -> float | None:
    """The first-disbursement wait among those that have had a disbursement.

    The projects still waiting are excluded rather than counted as zero.
    """
    if context.apr is None:
        return None
    disbursing = [
        record
        for record in context.apr.non_investment()
        if record.funds_disbursed and record.funds_disbursed > 0
    ]
    return context.apr.months_to_first_disbursement(disbursing)


def noninv_months_completion(context: MetricContext) -> float | None:
    """Months from approving a non-investment project to completing it."""
    if context.apr is None:
        return None
    return context.apr.months_to_completion(context.apr.non_investment())


FUND_METRICS: tuple[Metric, ...] = (
    Metric(
        metric_id="ods_avoided_emissions",
        label="Total avoided emissions from ODS",
        section="From protecting the ozone layer to safeguarding climate and health",
        kind=Kind.SCALAR,
        unit=Unit.ODP_TONNES,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field="constance config TOTAL_AVOIDED_EMISSIONS_OF_ODS_IN_ODP_TONNES",
        compute=manual(
            "TOTAL_AVOIDED_EMISSIONS_OF_ODS_IN_ODP_TONNES", True, decimals=1
        ),
    ),
    Metric(
        metric_id="controlled_substances_avoided_emissions",
        label="Total avoided emissions from controlled substances",
        section="From protecting the ozone layer to safeguarding climate and health",
        kind=Kind.SCALAR,
        unit=Unit.CO2EQ_TONNES,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field=(
            "constance "
            "TOTAL_AVOIDED_EMISSIONS_OF_CONTROLLED_SUBSTANCES_IN_CO2_EQ_TONNES "
            "(+EXPECTED_AVOIDED_EMISSIONS_FROM_HFCS_IN_CO2_EQ_TONNES)"
        ),
        compute=manual(
            "TOTAL_AVOIDED_EMISSIONS_OF_CONTROLLED_SUBSTANCES_IN_CO2_EQ_TONNES",
            True,
            decimals=1,
        ),
    ),
    Metric(
        metric_id="hfc_expected_avoided_emissions",
        label="Expected avoided emissions from HFCs",
        section="From protecting the ozone layer to safeguarding climate and health",
        kind=Kind.SCALAR,
        unit=Unit.CO2EQ_TONNES,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field=(
            "constance "
            "TOTAL_AVOIDED_EMISSIONS_OF_CONTROLLED_SUBSTANCES_IN_CO2_EQ_TONNES "
            "(+EXPECTED_AVOIDED_EMISSIONS_FROM_HFCS_IN_CO2_EQ_TONNES)"
        ),
        compute=manual(
            "EXPECTED_AVOIDED_EMISSIONS_FROM_HFCS_IN_CO2_EQ_TONNES", True, decimals=1
        ),
    ),
    Metric(
        metric_id="hfc_expected_savings_to_society",
        label="Total expected savings to society from avoided HFC emissions",
        section="From protecting the ozone layer to safeguarding climate and health",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field=("constance " "TOTAL_EXPECTED_SAVINGS_TO_SOCIETY_HFC "),
        compute=manual("TOTAL_EXPECTED_SAVINGS_TO_SOCIETY_HFC", True, "$", 2),
    ),
    Metric(
        metric_id="savings_to_society",
        label="Total savings to society from avoided ODS emissions",
        section="From protecting the ozone layer to safeguarding climate and health",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field="constance TOTAL_SAVINGS_TO_SOCIETY_IN_US_DOLLAR",
        compute=manual("TOTAL_SAVINGS_TO_SOCIETY_IN_US_DOLLAR", True, "$", 2),
    ),
    Metric(
        metric_id="grant_funding_pledged",
        label="Grant funding pledged",
        section="Empowering the transition",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="external pledged contributions",
        db_source="EXTERNAL",
        src_model_field="none (pledged contributions)",
        compute=grant_funding_pledged,
    ),
    Metric(
        metric_id="ods_cost_per_odp_tonne",
        label="Cost to the Fund to remove one ODP tonne of ODS",
        section="Maximum impact minimum cost",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field="constance COST_TO_THE_FUND_TO_REMOVE_1_ODP_TONNE_FROM_ODS",
        compute=manual(
            "COST_TO_THE_FUND_TO_REMOVE_1_ODP_TONNE_FROM_ODS",
            True,
            "$",
            2,
            keep_zeros=True,
        ),
    ),
    Metric(
        metric_id="controlled_substances_cost_per_co2eq_tonne",
        label="Cost to the Fund to remove one CO2-eq tonne of controlled substances",
        section="Maximum impact minimum cost",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field=(
            "constance "
            "COST_TO_THE_FUND_TO_REMOVE_1_CO2_EQ_TONNE_FROM_CONTROLLED_SUBSTANCES"
        ),
        compute=manual(
            "COST_TO_THE_FUND_TO_REMOVE_1_CO2_EQ_TONNE_FROM_CONTROLLED_SUBSTANCES",
            True,
            "$",
            2,
            keep_zeros=True,
        ),
    ),
    Metric(
        metric_id="hfc_expected_cost_per_co2eq_tonne",
        label="Expected cost to the Fund to remove one CO2-eq tonne of HFCs",
        section="Maximum impact minimum cost",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="manual admin field",
        db_source="MANUAL-CONSTANCE",
        src_model_field=(
            "constance EXPECTED_COST_TO_THE_FUND_TO_REMOVE_1_CO2_EQ_TONNE_FROM_HFCS"
        ),
        compute=manual(
            "EXPECTED_COST_TO_THE_FUND_TO_REMOVE_1_CO2_EQ_TONNE_FROM_HFCS", True, "$", 2
        ),
    ),
    Metric(
        metric_id="ods_phased_out",
        label="ODS phased out",
        section="Real reductions lasting results",
        kind=Kind.SCALAR,
        unit=Unit.ODP_TONNES,
        disposition=Disposition.COMPUTE,
        formula=(
            "sum(Total phase-out (ODP tonnes)) over is_ods projects (dashboard "
            "export; incl. production)"
        ),
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_phase_out_odp_tonnes",
        compute=ods_phased_out,
    ),
    Metric(
        metric_id="ods_funding_approved",
        label="Grant funding behind ODS phase-out",
        section="Real reductions lasting results",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula=(
            "Sum approved funding over is_ods AND Type not in {Institutional "
            "strengthening}"
        ),
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc, filtered is_ods",
        compute=ods_funding_approved,
    ),
    Metric(
        metric_id="hfc_phased_out",
        label="HFCs phased out",
        section="Real reductions lasting results",
        kind=Kind.SCALAR,
        unit=Unit.CO2EQ_TONNES,
        disposition=Disposition.COMPUTE,
        formula=(
            "sum(Total phase-out (CO2-eq tonnes)) over is_hfc projects (dashboard "
            "export; incl. production)"
        ),
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_phase_out_co2_tonnes",
        compute=hfc_phased_out,
    ),
    Metric(
        metric_id="hfc_funding_approved",
        label="Grant funding behind HFC phase-out",
        section="Real reductions lasting results",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="Sum approved funding over is_hfc projects",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc, filtered is_hfc",
        compute=hfc_funding_approved,
    ),
    Metric(
        metric_id="baseline_phased_out_by_substance",
        label="Baseline consumption phased out, by substance",
        section="Baseline consumption phased out by substance (%)",
        kind=Kind.TABLE,
        unit=Unit.PERCENT,
        disposition=Disposition.COMPUTE,
        formula=(
            "phased_out / baseline per family; Other ODS is a real 100%, HFC and "
            "HCFC have their baseline calculated using the total_phase_out_co2_tonnes and"
            "total_phase_out_odp_tonnes and baseline are defined in HCFC_BASELINE and HFC_BASELINE"
        ),
        db_source="EXTERNAL",
        src_model_field=(
            "numerator Project.total_phase_out_odp_tonnes by family; "
            "numerator Project.total_phase_out_co2_tonnes by family; "
            "constance config HCFC_BASELINE"
            "constance config HFC_BASELINE"
        ),
        compute=baseline_phased_out_by_substance,
    ),
    Metric(
        metric_id="pct_countries_met",
        label="Countries meeting their targets",
        section="National implementation and reach",
        kind=Kind.SCALAR,
        unit=Unit.PERCENT,
        disposition=Disposition.STATIC,
        formula="hardcoded",
        db_source="MANUAL",
        src_model_field="none",
        compute=static(95),
    ),
    Metric(
        metric_id="countries_capacity",
        label="Countries receiving capacity-building support",
        section="Building capacity strengthening compliance",
        kind=Kind.SCALAR,
        unit=Unit.COUNT,
        disposition=Disposition.STATIC,
        formula="hardcoded",
        db_source="MANUAL",
        src_model_field="none",
        compute=static(144),
    ),
    Metric(
        metric_id="countries_assisted",
        label="Countries assisted",
        section="National implementation and reach",
        kind=Kind.SCALAR,
        unit=Unit.COUNT,
        disposition=Disposition.STATIC,
        formula="hardcoded",
        db_source="DB-COMPUTABLE",
        src_model_field=(
            "distinct Project.country where Country.location_type='Country'"
        ),
        compute=static(144),
    ),
    Metric(
        metric_id="funds_approved",
        label="Funds approved",
        section="Targeted support for developing countries",
        kind=Kind.BREAKDOWN,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="Sum (funds approved + PSC) over latest codes",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc",
        compute=funds_approved,
    ),
    Metric(
        metric_id="funds_lvc_split",
        label="Funds approved by LVC status",
        section="Targeted support for developing countries",
        kind=Kind.BREAKDOWN,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula=("Sum (funds+PSC) grouped by classify.lvc_status"),
        db_source="DB-COMPUTABLE",
        src_model_field=("Country.is_lvc"),
        compute=funds_lvc_split,
    ),
    Metric(
        metric_id="funds_disbursed_lvc_split",
        label="Funds disbursed by LVC status",
        section="Targeted support for developing countries",
        kind=Kind.BREAKDOWN,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula=(
            "sum(Funds Disbursed + Support Cost Disbursed (US$)) grouped by classify.lvc_status"
        ),
        db_source="NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed by Country.is_lvc",
        compute=funds_disbursed_lvc_split,
    ),
    Metric(
        metric_id="funds_disbursed",
        label="Funds disbursed",
        section="Targeted support for developing countries",
        kind=Kind.BREAKDOWN,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula=(
            "sum(Funds Disbursed + Support Cost Disbursed (US$)) over the full APR export (status= → all "
            "statuses); active-cycle = ONG+COM subset"
        ),
        db_source="NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed",
        compute=funds_disbursed,
    ),
    Metric(
        metric_id="funds_approved_funds_disbursed_lvc_split",
        label="Funds split by lvc donut",
        section="Targeted support for developing countries",
        kind=Kind.SERIES,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula=("funds_lvc_split + unds_disbursed"),
        db_source="NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed + Country.is_lvc",
        compute=funds_approved_funds_disbursed_lvc_split,
    ),
    Metric(
        metric_id="projects_approved_total",
        label="Total number of projects",
        section="Total number of projects",
        kind=Kind.BREAKDOWN,
        unit=Unit.COUNT,
        disposition=Disposition.COMPUTE,
        formula="count(distinct code) where status not in {Transferred; Closed}",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.code, Project.status",
        compute=lambda context: count_project_grains(context.projects, True),
    ),
    Metric(
        metric_id="completed_count",
        label="Completed projects",
        section="Completed projects and amount of funds approved",
        kind=Kind.SCALAR,
        unit=Unit.COUNT,
        disposition=Disposition.COMPUTE,
        formula="count(code) where status in {Completed; Financially completed}",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.code, Project.status",
        compute=lambda context: count_for(context, *COMPLETED_STATUS_CODES),
    ),
    Metric(
        metric_id="completed_funding",
        label="Funding approved for completed projects",
        section="Completed projects and amount of funds approved",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="Sum funding over the #22 completed set",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund+psc filtered completed",
        compute=lambda context: format_number(
            funds_for(context, *COMPLETED_STATUS_CODES), 0, "$"
        ),
    ),
    Metric(
        metric_id="completed_end_year",
        label="Most recent reporting year",
        section="Completed projects and amount of funds approved",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="latest endorsed APR year",
        db_source="NEEDS-APR",
        src_model_field="AnnualProgressReport.year (max)",
        compute=lambda context: context.apr_year,
    ),
    Metric(
        metric_id="ongoing_count",
        label="Ongoing projects",
        section="Ongoing projects and amount of funds approved",
        kind=Kind.SCALAR,
        unit=Unit.COUNT,
        disposition=Disposition.COMPUTE,
        formula="count(code) where status == Ongoing",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.code, Project.status",
        compute=lambda context: count_for(context, *ONGOING_STATUS_CODES),
    ),
    Metric(
        metric_id="ongoing_funding",
        label="Funding approved for ongoing projects",
        section="Ongoing projects and amount of funds approved",
        kind=Kind.SCALAR,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="Sum funding over ongoing set",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund+psc filtered ongoing",
        compute=lambda context: format_number(
            funds_for(context, *ONGOING_STATUS_CODES), 0, "$"
        ),
    ),
    Metric(
        metric_id="by_agency",
        label="Projects and funding by agency",
        section="Global partnerships for project delivery",
        kind=Kind.TABLE,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="groupby per-component 'Agency'; count codes + Sum funding",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.agency (per-component) -> Agency.name",
        compute=by_agency,
    ),
    Metric(
        metric_id="investment_timeline",
        label="Investment project timeline",
        section="Timeline for investment projects",
        kind=Kind.BREAKDOWN,
        unit=Unit.MONTHS,
        disposition=Disposition.COMPUTE,
        formula=(
            "avg(first disbursement - approved) & avg completion duration; "
            "Type=Investment"
        ),
        db_source="NEEDS-APR",
        src_model_field=(
            "AnnualProjectReport.date_first_disbursement + date_approved_denorm "
            "(computed avg)"
        ),
        compute=investment_timeline,
    ),
    Metric(
        metric_id="inv_months_first_disb",
        label="Months to first disbursement, investment projects",
        section="Timeline for investment projects",
        kind=Kind.SCALAR,
        unit=Unit.MONTHS,
        disposition=Disposition.COMPUTE,
        formula="avg(first disbursement - approved) Type=Investment",
        db_source="NEEDS-APR",
        src_model_field="AnnualProjectReport.date_first_disbursement",
        compute=inv_months_first_disb,
    ),
    Metric(
        metric_id="inv_months_completion",
        label="Months to completion, investment projects",
        section="Timeline for investment projects",
        kind=Kind.SCALAR,
        unit=Unit.MONTHS,
        disposition=Disposition.COMPUTE,
        formula="avg completion duration from inventory Type=Investment",
        db_source="NEEDS-APR",
        src_model_field=(
            "AnnualProjectReport.date_actual_completion / date_approved_denorm"
        ),
        compute=inv_months_completion,
    ),
    Metric(
        metric_id="non_investment_timeline",
        label="Non-Investment project timeline",
        section="Timeline for non-investment projects",
        kind=Kind.BREAKDOWN,
        unit=Unit.MONTHS,
        disposition=Disposition.COMPUTE,
        formula=(
            "avg(first disbursement - approved) & avg completion duration; "
            "Type=non-Investment"
        ),
        db_source="NEEDS-APR",
        src_model_field=(
            "AnnualProjectReport.date_first_disbursement + date_approved_denorm "
            "(computed avg)"
        ),
        compute=non_investment_timeline,
    ),
    Metric(
        metric_id="noninv_first_disbursement_scope",
        label=(
            "Months to first disbursement, non-investment projects with at "
            "least one disbursement"
        ),
        section="Timeline for non-investment projects",
        kind=Kind.SCALAR,
        unit=Unit.MONTHS,
        disposition=Disposition.COMPUTE,
        formula=(
            "avg(first disbursement - approved); non-Investment; >=1 disbursement "
            "only"
        ),
        db_source="NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + date_first_disbursement",
        compute=noninv_first_disbursement_scope,
    ),
    Metric(
        metric_id="noninv_months_first_disb",
        label="Months to first disbursement, non-investment projects",
        section="Timeline for non-investment projects",
        kind=Kind.SCALAR,
        unit=Unit.MONTHS,
        disposition=Disposition.COMPUTE,
        formula="avg(first disbursement - approved) non-Investment",
        db_source="NEEDS-APR",
        src_model_field="AnnualProjectReport.date_first_disbursement",
        compute=noninv_months_first_disb,
    ),
    Metric(
        metric_id="noninv_months_completion",
        label="Months to completion, non-investment projects",
        section="Timeline for non-investment projects",
        kind=Kind.SCALAR,
        unit=Unit.MONTHS,
        disposition=Disposition.COMPUTE,
        formula="avg completion duration from inventory non-Investment",
        db_source="NEEDS-APR",
        src_model_field=(
            "AnnualProjectReport.date_actual_completion / date_approved_denorm"
        ),
        compute=noninv_months_completion,
    ),
    Metric(
        metric_id="portfolio_projects",
        label="Projects in the portfolio",
        section="Our project portfolio",
        kind=Kind.SCALAR,
        unit=Unit.COUNT,
        disposition=Disposition.COMPUTE,
        formula="same source as #37",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.code (all)",
        compute=portfolio_projects,
    ),
    Metric(
        metric_id="countries_portfolio",
        label="Developing countries in the portfolio",
        section="Our project portfolio",
        kind=Kind.SCALAR,
        unit=Unit.COUNT,
        disposition=Disposition.STATIC,
        formula="hardcoded",
        db_source="MANUAL",
        src_model_field="none",
        compute=static(144),
    ),
    Metric(
        metric_id="portfolio_projects_rounded",
        label="Portfolio total, rounded down to the nearest thousand",
        section="10K+ TOTAL NUMBER OF PROJECTS",
        kind=Kind.SCALAR,
        unit=Unit.COUNT,
        disposition=Disposition.COMPUTE,
        formula="count(distinct LATEST code) floor to nearest 1000 append '+'",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.code (latest)",
        compute=portfolio_projects_rounded,
    ),
    Metric(
        metric_id="by_region",
        label="Projects and funding by region",
        section="From global commitments to regional action",
        kind=Kind.TABLE,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count codes by region + Sum funding",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.code by Region (Country.parent chain)",
        compute=by_region,
    ),
    Metric(
        metric_id="regional_network_donut",
        label="Regional network donut",
        section="From global commitments to regional action",
        kind=Kind.SERIES,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="by_region.<region>.funds_plus_psc, Global shown as Other",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc by Region",
        compute=regional_network_donut,
    ),
    Metric(
        metric_id="theme_donut",
        label="Funds approved by theme donut",
        section="From global commitments to regional action",
        kind=Kind.SERIES,
        unit=Unit.USD,
        disposition=Disposition.COMPUTE,
        formula="theme_<theme>_funds_approved for the six themes",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc by theme",
        compute=theme_donut,
    ),
    Metric(
        metric_id="theme_consumption",
        label="Consumption projects",
        section="Consumption projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="residual theme (first-match-wins; Consumption last)",
        db_source="DB-COMPUTABLE-MESSY",
        src_model_field="Project classification (residual)",
        compute=partial(theme, name=classify.THEME_CONSUMPTION),
    ),
    Metric(
        metric_id="theme_consumption_number_of_projects",
        label="Consumption projects number of projects",
        section="Consumption projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Consumption",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_count, name=classify.THEME_CONSUMPTION),
    ),
    Metric(
        metric_id="theme_consumption_funds_approved",
        label="Consumption projects funds approved",
        section="Consumption projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Consumption",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_approved, name=classify.THEME_CONSUMPTION),
    ),
    Metric(
        metric_id="theme_consumption_funds_disbursed",
        label="Consumption projects funds disbursed",
        section="Consumption projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Consumption",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_disbursed, name=classify.THEME_CONSUMPTION),
    ),
    Metric(
        metric_id="theme_production",
        label="Production projects",
        section="Production projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Production flag",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.production / cluster / sector",
        compute=partial(theme, name=classify.THEME_PRODUCTION),
    ),
    Metric(
        metric_id="theme_production_number_of_projects",
        label="Production projects number of projects",
        section="Production projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Production",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_count, name=classify.THEME_PRODUCTION),
    ),
    Metric(
        metric_id="theme_production_funds_approved",
        label="Production projects funds approved",
        section="Production projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Production",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_approved, name=classify.THEME_PRODUCTION),
    ),
    Metric(
        metric_id="theme_production_funds_disbursed",
        label="Production projects funds disbursed",
        section="Production projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Production",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_disbursed, name=classify.THEME_PRODUCTION),
    ),
    Metric(
        metric_id="theme_ee",
        label="Energy efficiency projects",
        section="Energy efficiency projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="EE cluster OR funding window in {89/6;91/65;94/60;95/87}",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.cluster / Funding window",
        compute=partial(theme, name=classify.THEME_ENERGY_EFFICIENCY),
    ),
    Metric(
        metric_id="theme_ee_number_of_projects",
        label="Energy efficiency projects number of projects",
        section="Energy efficiency projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Energy efficiency",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_count, name=classify.THEME_ENERGY_EFFICIENCY),
    ),
    Metric(
        metric_id="theme_ee_funds_approved",
        label="Energy efficiency projects funds approved",
        section="Energy efficiency projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Energy efficiency",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_approved, name=classify.THEME_ENERGY_EFFICIENCY),
    ),
    Metric(
        metric_id="theme_ee_funds_disbursed",
        label="Energy efficiency projects funds disbursed",
        section="Energy efficiency projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Energy efficiency",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_disbursed, name=classify.THEME_ENERGY_EFFICIENCY),
    ),
    Metric(
        metric_id="theme_disposal",
        label="Disposal projects",
        section="Disposal projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Disposal type/cluster OR funding window 91/66",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.cluster/sector / Funding window",
        compute=partial(theme, name=classify.THEME_DISPOSAL),
    ),
    Metric(
        metric_id="theme_disposal_number_of_projects",
        label="Disposal projects number of projects",
        section="Disposal projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Disposal",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_count, name=classify.THEME_DISPOSAL),
    ),
    Metric(
        metric_id="theme_disposal_funds_approved",
        label="Disposal projects funds approved",
        section="Disposal projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Disposal",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_approved, name=classify.THEME_DISPOSAL),
    ),
    Metric(
        metric_id="theme_disposal_funds_disbursed",
        label="Disposal projects funds disbursed",
        section="Disposal projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Disposal",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_disbursed, name=classify.THEME_DISPOSAL),
    ),
    Metric(
        metric_id="theme_hfc23",
        label="HFC-23 projects",
        section="HFC-23 projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Emission Control cluster",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.cluster (Emission Control)",
        compute=partial(theme, name=classify.THEME_HFC23),
    ),
    Metric(
        metric_id="theme_hfc23_number_of_projects",
        label="HFC-23 projects number of projects",
        section="HFC-23 projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == HFC-23",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_count, name=classify.THEME_HFC23),
    ),
    Metric(
        metric_id="theme_hfc23_funds_approved",
        label="HFC-23 projects funds approved",
        section="HFC-23 projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == HFC-23",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_approved, name=classify.THEME_HFC23),
    ),
    Metric(
        metric_id="theme_hfc23_funds_disbursed",
        label="HFC-23 projects funds disbursed",
        section="HFC-23 projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == HFC-23",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_funds_disbursed, name=classify.THEME_HFC23),
    ),
    Metric(
        metric_id="theme_is",
        label="Institutional strengthening projects",
        section="Institutional strengthening projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Institutional strengthening",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme, name=classify.THEME_INSTITUTIONAL_STRENGTHENING),
    ),
    Metric(
        metric_id="theme_is_number_of_projects",
        label="Institutional strengthening projects number of projects",
        section="Institutional strengthening projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Institutional strengthening",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(theme_count, name=classify.THEME_INSTITUTIONAL_STRENGTHENING),
    ),
    Metric(
        metric_id="theme_is_funds_approved",
        label="Institutional strengthening projects funds approved",
        section="Institutional strengthening projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Institutional strengthening",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(
            theme_funds_approved, name=classify.THEME_INSTITUTIONAL_STRENGTHENING
        ),
    ),
    Metric(
        metric_id="theme_is_funds_disbursed",
        label="Institutional strengthening projects funds disbursed",
        section="Institutional strengthening projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Type == Institutional strengthening",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.project_type (IS)",
        compute=partial(
            theme_funds_disbursed, name=classify.THEME_INSTITUTIONAL_STRENGTHENING
        ),
    ),
    Metric(
        metric_id="sector_ac",
        label="Air-conditioning projects",
        section="Air-conditioning projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count + Sum approved funding by sector=AC; disbursed NOT AVAILABLE",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field=(
            "approved: Project.total_fund by sector; disbursed: "
            "AnnualProjectReport.funds_disbursed + support_cost_disbursed by project.sector"
        ),
        compute=partial(sector, bucket=classify.SECTOR_AIR_CONDITIONING),
    ),
    Metric(
        metric_id="sector_ac_number_of_projects",
        label="Air-conditioning projects number of projects",
        section="Air-conditioning projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count of projects",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.id",
        compute=partial(sector_count, bucket=classify.SECTOR_AIR_CONDITIONING),
    ),
    Metric(
        metric_id="sector_ac_funds_approved",
        label="Air-conditioning projects funds approved",
        section="Air-conditioning projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum approved funding;",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc",
        compute=partial(sector_funds_approved, bucket=classify.SECTOR_AIR_CONDITIONING),
    ),
    Metric(
        metric_id="sector_ac_funds_disbursed",
        label="Air-conditioning projects funds disbursed",
        section="Air-conditioning projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum of funds + support cost disbursed from apr",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed",
        compute=partial(
            sector_funds_disbursed, bucket=classify.SECTOR_AIR_CONDITIONING
        ),
    ),
    Metric(
        metric_id="sector_ref",
        label="Refrigeration projects",
        section="Refrigeration projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count + Sum approved funding; disbursed NOT AVAILABLE",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="(same as #47)",
        compute=partial(sector, bucket=classify.SECTOR_REFRIGERATION),
    ),
    Metric(
        metric_id="sector_ref_number_of_projects",
        label="Refrigeration projects number of projects",
        section="Refrigeration projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count of projects",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.id",
        compute=partial(sector_count, bucket=classify.SECTOR_REFRIGERATION),
    ),
    Metric(
        metric_id="sector_ref_funds_approved",
        label="Refrigeration projects funds approved",
        section="Refrigeration projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum approved funding;",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc",
        compute=partial(sector_funds_approved, bucket=classify.SECTOR_REFRIGERATION),
    ),
    Metric(
        metric_id="sector_ref_funds_disbursed",
        label="Refrigeration projects funds disbursed",
        section="Refrigeration projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum of funds + support cost disbursed from apr",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed",
        compute=partial(sector_funds_disbursed, bucket=classify.SECTOR_REFRIGERATION),
    ),
    Metric(
        metric_id="sector_srv",
        label="Servicing projects",
        section="Servicing projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count + Sum approved funding; disbursed NOT AVAILABLE",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="(same as #47)",
        compute=partial(sector, bucket=classify.SECTOR_SERVICING),
    ),
    Metric(
        metric_id="sector_srv_number_of_projects",
        label="Servicing projects number of projects",
        section="Servicing projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count of projects",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.id",
        compute=partial(sector_count, bucket=classify.SECTOR_SERVICING),
    ),
    Metric(
        metric_id="sector_srv_funds_approved",
        label="Servicing projectss funds approved",
        section="Servicing projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum approved funding;",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc",
        compute=partial(sector_funds_approved, bucket=classify.SECTOR_SERVICING),
    ),
    Metric(
        metric_id="sector_srv_funds_disbursed",
        label="Servicing projects funds disbursed",
        section="Servicing projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum of funds + support cost disbursed from apr",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed",
        compute=partial(sector_funds_disbursed, bucket=classify.SECTOR_SERVICING),
    ),
    Metric(
        metric_id="sector_foam",
        label="Foam projects",
        section="Foam projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count + Sum approved funding; disbursed NOT AVAILABLE",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="(same as #47)",
        compute=partial(sector, bucket=classify.SECTOR_FOAM),
    ),
    Metric(
        metric_id="sector_foam_number_of_projects",
        label="Foam projects number of projects",
        section="Foam projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count of projects",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.id",
        compute=partial(sector_count, bucket=classify.SECTOR_FOAM),
    ),
    Metric(
        metric_id="sector_foam_funds_approved",
        label="Foam projects funds approved",
        section="Foam projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum approved funding;",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc",
        compute=partial(sector_funds_approved, bucket=classify.SECTOR_FOAM),
    ),
    Metric(
        metric_id="sector_foam_funds_disbursed",
        label="Foam projects funds disbursed",
        section="Foam projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum of funds + support cost disbursed from apr",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed",
        compute=partial(sector_funds_disbursed, bucket=classify.SECTOR_FOAM),
    ),
    Metric(
        metric_id="sector_aerosol",
        label="Aerosol projects",
        section="Aerosol projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count + Sum approved funding; disbursed NOT AVAILABLE",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="(same as #47)",
        compute=partial(sector, bucket=classify.SECTOR_AEROSOL),
    ),
    Metric(
        metric_id="sector_aerosol_number_of_projects",
        label="Aerosol projects number of projects",
        section="Aerosol projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count of projects",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.id",
        compute=partial(sector_count, bucket=classify.SECTOR_AEROSOL),
    ),
    Metric(
        metric_id="sector_aerosol_funds_approved",
        label="Aerosol projects funds approved",
        section="Aerosol projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum approved funding;",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc",
        compute=partial(sector_funds_approved, bucket=classify.SECTOR_AEROSOL),
    ),
    Metric(
        metric_id="sector_aerosol_funds_disbursed",
        label="Aerosol projects funds disbursed",
        section="Aerosol projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum of funds + support cost disbursed from apr",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed",
        compute=partial(sector_funds_disbursed, bucket=classify.SECTOR_AEROSOL),
    ),
    Metric(
        metric_id="sector_solvent",
        label="Solvent projects",
        section="Solvent projects",
        kind=Kind.BREAKDOWN,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count + Sum approved funding + Sum of funds + support cost disbursed from apr",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="(same as #47)",
        compute=partial(sector, bucket=classify.SECTOR_SOLVENT),
    ),
    Metric(
        metric_id="sector_solvent_number_of_projects",
        label="Solvent projects number of projects",
        section="Solvent projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="count of projects",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.id",
        compute=partial(sector_count, bucket=classify.SECTOR_SOLVENT),
    ),
    Metric(
        metric_id="sector_solvent_funds_approved",
        label="Solvent projects funds approved",
        section="Solvent projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum approved funding;",
        db_source="DB-COMPUTABLE",
        src_model_field="Project.total_fund + support_cost_psc",
        compute=partial(sector_funds_approved, bucket=classify.SECTOR_SOLVENT),
    ),
    Metric(
        metric_id="sector_solvent_funds_disbursed",
        label="Solvent projects funds disbursed",
        section="Solvent projects",
        kind=Kind.SCALAR,
        unit=None,
        disposition=Disposition.COMPUTE,
        formula="Sum of funds + support cost disbursed from apr",
        db_source="DB-COMPUTABLE+NEEDS-APR",
        src_model_field="AnnualProjectReport.funds_disbursed + support_cost_disbursed",
        compute=partial(sector_funds_disbursed, bucket=classify.SECTOR_SOLVENT),
    ),
)

FUND_METRICS_BY_ID = index_metrics(FUND_METRICS, "FUND_METRICS")
