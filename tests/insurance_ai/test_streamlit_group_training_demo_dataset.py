import json
import inspect
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

from apps.insurance_ai.app import (
    CONVERSION_CLOSED,
    DATE_RANGE_7_DAYS,
    DATE_RANGE_TODAY,
    PRIORITY_HIGH,
    build_agent_coaching_plan,
    customer_followup_recommendation_key,
    filter_customers,
    filter_daily_logs,
    filter_reviews,
    report_agents,
    render_demo_dataset_controls,
)
from apps.insurance_ai.services.demo_dataset_service import (
    DEMO_AGENT_PREFIX,
    DEMO_CUSTOMER_PREFIX,
    DEMO_LOG_PREFIX,
    DEMO_REVIEW_PREFIX,
    DEMO_SCORE_PREFIX,
    count_demo_dataset,
    generate_demo_dashboard_metrics,
    reset_demo_dataset,
    seed_demo_dataset,
)
from apps.insurance_ai.domain.models import Customer, CustomerStage, DailyActivityLog, User, UserRole
from apps.insurance_ai.domain.services.dashboard_service import DashboardService
from apps.insurance_ai.domain.services.repository import build_in_memory_repository
from apps.insurance_ai.domain.services.sqlite_repository import DEFAULT_TEAM_ID


TENANT_ID = "tenant_buildway_demo"
REPO_ROOT = Path(__file__).resolve().parents[2]
I18N_DIR = REPO_ROOT / "apps" / "insurance_ai" / "i18n"
APP_PATH = str(REPO_ROOT / "apps" / "insurance_ai" / "app.py")


def test_demo_dataset_can_seed_20_agents():
    repo = build_in_memory_repository()

    counts = seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    demo_agents = [user for user in repo.list_users(TENANT_ID) if user.id.startswith(DEMO_AGENT_PREFIX)]

    assert counts["agents"] == 20
    assert len(demo_agents) == 20
    assert repo.get_user(TENANT_ID, "demo_agent_001") is not None
    assert demo_agents[0].name
    assert "Demo Agent" in demo_agents[0].name


def test_demo_dataset_can_seed_200_customers():
    repo = build_in_memory_repository()

    counts = seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    demo_customers = [customer for customer in repo.list_customers(TENANT_ID) if customer.id.startswith(DEMO_CUSTOMER_PREFIX)]

    assert counts["customers"] == 200
    assert len(demo_customers) == 200
    assert repo.get_customer(TENANT_ID, "demo_customer_001") is not None
    assert any("陳" in customer.name or "李" in customer.name for customer in demo_customers)
    assert any("保障" in customer.notes or "保險" in customer.notes for customer in demo_customers)


def test_demo_dataset_can_seed_500_activity_logs_and_reviews():
    repo = build_in_memory_repository()

    counts = seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    demo_logs = [log for log in repo.list_logs(TENANT_ID) if log.id.startswith(DEMO_LOG_PREFIX)]
    dashboard = DashboardService(repo).manager_dashboard(TENANT_ID, "mgr_001", UserRole.MANAGER)

    assert counts["daily_logs"] == 500
    assert len(demo_logs) == 500
    assert any(log.id == "demo_log_001" for log in demo_logs)
    assert len([review for review in dashboard["reviews"] if review.agent_id.startswith(DEMO_AGENT_PREFIX)]) == 500
    assert len([score for score in dashboard["closing_scores"] if score.agent_id.startswith(DEMO_AGENT_PREFIX)]) == 500


def test_demo_dataset_creates_ai_training_reviews():
    repo = build_in_memory_repository()

    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")

    demo_reviews = [review for review in repo.list_reviews(TENANT_ID) if review.id.startswith(DEMO_REVIEW_PREFIX)]

    assert len(demo_reviews) == 500
    assert any(review.id == "demo_review_001" for review in demo_reviews)


def test_demo_dataset_creates_hidden_scores():
    repo = build_in_memory_repository()

    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    demo_scores = [score for score in repo.list_closing_scores(TENANT_ID) if score.id.startswith(DEMO_SCORE_PREFIX)]

    assert len(demo_scores) == 500
    assert any(score.id == "demo_score_001" for score in demo_scores)


def test_reset_demo_dataset_removes_only_demo_records():
    repo = build_in_memory_repository()
    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    repo.add_customer(
        Customer(
            TENANT_ID,
            DEFAULT_TEAM_ID,
            "agt_001",
            "Real Customer",
            CustomerStage.WARM,
            id="cust_real_001",
        )
    )
    repo.add_daily_log(
        DailyActivityLog(
            TENANT_ID,
            DEFAULT_TEAM_ID,
            "agt_001",
            date.today(),
            1,
            1,
            id="log_real_001",
        )
    )

    reset_demo_dataset(repo, TENANT_ID)

    assert [user for user in repo.list_users(TENANT_ID) if user.id.startswith(DEMO_AGENT_PREFIX)] == []
    assert [customer for customer in repo.list_customers(TENANT_ID) if customer.id.startswith(DEMO_CUSTOMER_PREFIX)] == []
    assert [log for log in repo.list_logs(TENANT_ID) if log.id.startswith(DEMO_LOG_PREFIX)] == []
    assert repo.get_user(TENANT_ID, "agt_001") is not None
    assert repo.get_customer(TENANT_ID, "cust_real_001") is not None
    assert any(log.id == "log_real_001" for log in repo.list_logs(TENANT_ID))


def test_demo_dataset_status_counts_all_seeded_records():
    repo = build_in_memory_repository()

    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")

    assert count_demo_dataset(repo, TENANT_ID) == {
        "agents": 20,
        "customers": 200,
        "daily_logs": 500,
        "reviews": 500,
        "closing_scores": 500,
    }


def test_customer_filters_by_status_agent_today_and_priority():
    repo = build_in_memory_repository()
    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    customers = repo.list_customers(TENANT_ID)

    hot_customers = filter_customers(customers, stage=CustomerStage.HOT.value)
    agent_customers = filter_customers(customers, agent_id="demo_agent_001")
    today_customers = filter_customers(customers, today_followup=True)
    high_priority = filter_customers(customers, priority=PRIORITY_HIGH)

    assert hot_customers
    assert all(customer.stage == CustomerStage.HOT for customer in hot_customers)
    assert agent_customers
    assert all(customer.agent_id == "demo_agent_001" for customer in agent_customers)
    assert today_customers
    assert all(customer.next_meeting_date == date.today() for customer in today_customers)
    assert high_priority
    assert all(customer.stage in {CustomerStage.HOT, CustomerStage.PROPOSAL} for customer in high_priority)


def test_daily_log_filters_by_date_range_and_closing_status():
    repo = build_in_memory_repository()
    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    logs = repo.list_logs(TENANT_ID)

    today_logs = filter_daily_logs(logs, date_range=DATE_RANGE_TODAY)
    week_closed_logs = filter_daily_logs(logs, date_range=DATE_RANGE_7_DAYS, closing_filter=CONVERSION_CLOSED)

    assert len(today_logs) == 20
    assert all(log.activity_date == date.today() for log in today_logs)
    assert week_closed_logs
    assert all(log.closing_count > 0 for log in week_closed_logs)
    assert all((date.today() - log.activity_date).days < 7 for log in week_closed_logs)


def test_ai_training_reviews_filter_by_risk():
    repo = build_in_memory_repository()
    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    reviews = repo.list_reviews(TENANT_ID)

    high_risk_reviews = filter_reviews(reviews, risk_level="High")

    assert high_risk_reviews
    assert all(review.risk_level == "High" for review in high_risk_reviews)


def test_customer_followup_recommendations_are_stage_specific():
    hot = Customer(TENANT_ID, DEFAULT_TEAM_ID, "demo_agent_001", "Hot", CustomerStage.HOT)
    proposal = Customer(TENANT_ID, DEFAULT_TEAM_ID, "demo_agent_001", "Proposal", CustomerStage.PROPOSAL)
    cold = Customer(TENANT_ID, DEFAULT_TEAM_ID, "demo_agent_001", "Cold", CustomerStage.COLD)

    assert customer_followup_recommendation_key(hot) == "recommendation.customer_hot"
    assert customer_followup_recommendation_key(proposal) == "recommendation.customer_proposal"
    assert customer_followup_recommendation_key(cold) == "recommendation.customer_cold"


def test_coaching_plan_detects_high_calls_low_appointments():
    logs = [
        DailyActivityLog(TENANT_ID, DEFAULT_TEAM_ID, "demo_agent_001", date.today(), call_count=40, whatsapp_count=10, appointment_count=1)
    ]

    plan = build_agent_coaching_plan(logs, [], [])

    assert plan["issue_key"] == "coaching.issue_appointment_conversion"


def test_coaching_plan_detects_high_appointments_low_closings():
    logs = [
        DailyActivityLog(TENANT_ID, DEFAULT_TEAM_ID, "demo_agent_001", date.today(), call_count=15, whatsapp_count=10, appointment_count=5, closing_count=0)
    ]

    plan = build_agent_coaching_plan(logs, [], [])

    assert plan["issue_key"] == "coaching.issue_closing_conversion"


def test_coaching_plan_detects_low_activity():
    logs = [
        DailyActivityLog(TENANT_ID, DEFAULT_TEAM_ID, "demo_agent_001", date.today(), call_count=3, whatsapp_count=2, appointment_count=0)
    ]

    plan = build_agent_coaching_plan(logs, [], [])

    assert plan["issue_key"] == "coaching.issue_low_activity"


def test_manager_dashboard_metrics_are_generated_from_demo_dataset():
    repo = build_in_memory_repository()
    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    dashboard = DashboardService(repo).manager_dashboard(TENANT_ID, "mgr_001", UserRole.MANAGER)
    customers = repo.list_customers(TENANT_ID, team_id=DEFAULT_TEAM_ID)

    metrics = generate_demo_dashboard_metrics(
        dashboard["agents"],
        customers,
        dashboard["daily_logs"],
        dashboard["reviews"],
        dashboard["closing_scores"],
    )

    assert metrics["team_total_customers"] == 200
    assert metrics["today_activity_count"] > 0
    assert metrics["weekly_followup_count"] > 0
    assert metrics["overdue_followup_count"] > 0
    assert metrics["high_potential_customer_count"] > 0
    assert metrics["low_active_agent_count"] > 0
    assert metrics["hidden_score_average"] > 0
    assert len(metrics["top_agents"]) == 5
    assert metrics["risk_agent_ids"]


def test_report_agents_lets_manager_see_demo_team_reviews_with_fallback():
    repo = build_in_memory_repository()
    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    manager = User(TENANT_ID, "mgr_new", "New Manager", "new.manager@buildway.demo", UserRole.MANAGER, DEFAULT_TEAM_ID)
    repo.add_user(manager)

    agent_ids = {agent.id for agent in report_agents(repo, manager)}
    visible_reviews = [review for review in repo.list_reviews(TENANT_ID) if review.agent_id in agent_ids]

    assert len(agent_ids) == 20
    assert all(agent_id.startswith(DEMO_AGENT_PREFIX) for agent_id in agent_ids)
    assert len(visible_reviews) == 500


def test_agent_only_sees_own_ai_reviews():
    repo = build_in_memory_repository()
    seed_demo_dataset(repo, TENANT_ID, DEFAULT_TEAM_ID, "mgr_001")
    agent = repo.get_user(TENANT_ID, f"{DEMO_AGENT_PREFIX}001")

    agent_ids = {visible_agent.id for visible_agent in report_agents(repo, agent)}
    visible_reviews = [review for review in repo.list_reviews(TENANT_ID) if review.agent_id in agent_ids]

    assert agent_ids == {f"{DEMO_AGENT_PREFIX}001"}
    assert len(visible_reviews) == 25
    assert len(agent_ids) < 20


def test_render_demo_dataset_controls_uses_unique_keys():
    source = inspect.getsource(render_demo_dataset_controls)

    assert "dashboard_demo_confirm_" in source
    assert "dashboard_demo_load_" in source
    assert "dashboard_demo_reset_" in source


def test_dashboard_page_does_not_raise_duplicate_element_id():
    at = AppTest.from_file(APP_PATH)
    at.session_state["gt_locale"] = "en"
    at.run(timeout=10)
    at.text_input[0].set_value("manager@buildway.demo")
    at.text_input[1].set_value("Manager123!")
    at.button[0].click()
    at.run(timeout=10)

    at.radio[0].set_value("Manager Dashboard")
    at.run(timeout=10)

    assert not at.exception


def test_demo_i18n_keys_match():
    zh = json.loads((I18N_DIR / "zh_HK.json").read_text(encoding="utf-8"))
    en = json.loads((I18N_DIR / "en.json").read_text(encoding="utf-8"))

    assert set(zh) == set(en)
    for key in [
        "demo.load_dataset",
        "demo.reset_dataset",
        "dashboard.team_total_customers",
        "dashboard.today_activity_count",
        "dashboard.top_agents",
        "demo.status_title",
        "demo.status_agents",
        "demo.status_customers",
        "demo.status_daily_logs",
        "demo.status_reviews",
        "demo.status_hidden_scores",
        "filter.agent",
        "priority.high",
        "recommendation.customer_hot",
        "coaching.title",
        "training.demo_insights",
    ]:
        assert key in zh
        assert key in en


def test_no_question_mark_garbage_in_zh_demo_insight_keys():
    zh = json.loads((I18N_DIR / "zh_HK.json").read_text(encoding="utf-8"))
    keys = [
        key
        for key in zh
        if key.startswith("demo.")
        or key in {
            "training.demo_insights",
            "training.today_recommendation",
            "training.today_recommendation_empty",
            "training.high_potential_customers",
            "training.followup_customers",
            "training.agent_activity_reminder",
            "training.manager_team_recommendation",
        }
    ]

    assert keys
    assert all("???" not in zh[key] for key in keys)
    assert zh["training.demo_insights"] == "AI 培訓洞察"
