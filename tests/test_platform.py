import pytest

from ccs_platform.pipeline import (
    build_medallion_plan,
    build_purview_record,
    summarize_release_readiness,
    validate_feed_contract,
)


def test_validate_feed_contract_rejects_missing_required_fields() -> None:
    with pytest.raises(ValueError, match="missing required fields: data_domain"):
        validate_feed_contract(
            {
                "feed_name": "referrals",
                "source_path": "abfss://landing/referrals/2026-03-12.parquet",
                "contains_sensitive_data": True,
                "owner_team": "analytics-platform",
            }
        )


def test_validate_feed_contract_normalizes_domain_and_catalogue_names() -> None:
    contract = validate_feed_contract(
        {
            "feed_name": "referrals",
            "data_domain": "community_care",
            "source_path": "abfss://landing/referrals/2026-03-12.parquet",
            "contains_sensitive_data": True,
            "owner_team": "analytics-platform",
        }
    )

    assert contract["catalog_name"] == "community_care_referrals"
    assert contract["target_layers"] == ["bronze", "silver", "gold"]


def test_build_medallion_plan_creates_synapse_to_gold_flow() -> None:
    contract = validate_feed_contract(
        {
            "feed_name": "referrals",
            "data_domain": "community_care",
            "source_path": "abfss://landing/referrals/2026-03-12.parquet",
            "contains_sensitive_data": False,
            "owner_team": "analytics-platform",
        }
    )

    plan = build_medallion_plan(contract)

    assert [step["name"] for step in plan] == [
        "bronze-ingest",
        "silver-standardise",
        "gold-publish",
    ]
    assert plan[0]["engine"] == "azure_synapse_pipeline"
    assert plan[1]["engine"] == "pyspark"
    assert plan[2]["dataset"] == "gold_referrals"


def test_build_medallion_plan_masks_sensitive_feeds_before_gold_publish() -> None:
    contract = validate_feed_contract(
        {
            "feed_name": "referrals",
            "data_domain": "community_care",
            "source_path": "abfss://landing/referrals/2026-03-12.parquet",
            "contains_sensitive_data": True,
            "owner_team": "analytics-platform",
        }
    )

    plan = build_medallion_plan(contract)

    assert plan[-1]["access_policy"] == "pseudonymised_gold"


def test_build_purview_record_captures_lineage_and_owner() -> None:
    contract = validate_feed_contract(
        {
            "feed_name": "referrals",
            "data_domain": "community_care",
            "source_path": "abfss://landing/referrals/2026-03-12.parquet",
            "contains_sensitive_data": True,
            "owner_team": "analytics-platform",
        }
    )

    record = build_purview_record(contract)

    assert record == {
        "asset_name": "community_care_referrals",
        "owner_team": "analytics-platform",
        "lineage": ["bronze_referrals", "silver_referrals", "gold_referrals"],
        "classification": "nhs_sensitive",
    }


def test_summarize_release_readiness_fails_when_controls_are_incomplete() -> None:
    summary = summarize_release_readiness(
        tests_passed=7,
        tests_total=8,
        purview_registered=False,
        documentation_ready=True,
        peer_review_complete=False,
    )

    assert summary["status"] == "fail"
    assert "purview registration incomplete" in summary["reasons"]
    assert "peer review incomplete" in summary["reasons"]


def test_summarize_release_readiness_passes_when_all_controls_are_met() -> None:
    summary = summarize_release_readiness(
        tests_passed=8,
        tests_total=8,
        purview_registered=True,
        documentation_ready=True,
        peer_review_complete=True,
    )

    assert summary == {"status": "pass", "reasons": []}
