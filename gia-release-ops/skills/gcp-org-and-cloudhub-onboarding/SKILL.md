---
name: gcp-org-and-cloudhub-onboarding
description: Onboard standalone GCP projects into a 0.00 USD Cloud Identity Free Organization, pre-clear post-2024 Secure-by-Default Org Policies for consumer Gmail IAP, clean up bootstrap projects via Project Deleter, activate SCC Standard V2 (0.00 USD), register App Hub topologies, and wire Cloud SQL Query Insights dashboards.
---

# GCP Organization Attachment, 0.00 USD SCC Standard, and Cloud Hub Onboarding

Use this procedure whenever attaching a standalone GCP project to a Cloud Identity Free Organization or configuring `0.00 USD` SCC Standard, App Hub, and Cloud SQL Query Insights observability. Halt before any Organization move or `terraform apply` (`DOOR-03`) until Leader approval is recorded.

## 1. Cloud Identity Free (`0.00 USD`) & Organization Bootstrap
1. **Incognito Single-Session Isolation**: Guide the operator to run `admin.google.com` and initial GCP Org setup inside an **Incognito** window signed in solely as `orgadmin@<domain>`. Mixing consumer `@gmail.com` (`/u/0/`) with `orgadmin@<domain>` (`/u/2/`) causes `google.com/a/autodns/registrar` `HTTP 401` errors and Console account snap-backs.
2. **Domain Verification Tab Behavior**: In Google's Domain Setup wizard, clicking `Go to Cloudflare` opens a new registrar tab while transforming the button on the previous `Domain setup` tab into **`Protect domain`**; once the `google-site-verification` `TXT` record is live in DNS, click **`Protect domain`** on that previous tab.
3. **Materializing a Missing Organization Node**: In `Select a project`, switch from `RECENT` (empty on new tenants) to **`ALL`**. If the Organization node has not materialized yet, create one empty `0.00 USD` project (`org-bootstrap-temp`, no billing linked) to trigger automatic Organization provisioning.
4. **Deleting the Bootstrap Project (`Project Deleter` Separation of Duties)**: Google Cloud's `Organization Administrator` (`roles/resourcemanager.organizationAdmin`) intentionally omits `resourcemanager.projects.delete`, leaving **Delete** greyed out for delegated admins. While `org-bootstrap-temp` is selected in `Manage resources`, click **`+ Add principal`** in the right-hand Permissions panel, grant **`Project Deleter`** (`roles/resourcemanager.projectDeleter`), refresh, and shut down the bootstrap project in Console (never run `gcloud projects delete` autonomously).

## 2. Pre-Clearing Post-2024 Secure-by-Default Organization Policies
Before migrating any project using consumer `@gmail.com` Cloud IAP bindings or encrypted Cloud SQL IPv4:
1. Grant `orgadmin@<domain>` `Organization Policy Administrator` at the Organization root.
2. Edit `constraints/iam.allowedPolicyMemberDomains` (*Domain restricted sharing*): choose **Override parent's policy** -> **Replace**, **delete the inherited `Allow "C0..."` rule row first** (Org Policy v2 rejects multiple unconditional rules), set a single **`Allow All`** rule -> **Done** -> **Set policy**. Confirm `constraints/sql.restrictPublicIp` (and `iam.managed.allowedPolicyMembers`, if active) is **Not enforced**.
3. Grant the operator's `@gmail.com` owner account `Organization Administrator`, `Organization Policy Administrator`, `Project Mover`, `Project Creator`, and `Security Center Admin` on the Organization, then migrate the project in `Manage resources`.

## 3. `0.00 USD` SCC Standard V2, App Hub Topology, and Query Insights Metrics
1. **Free-Tier Cost Locks (`0.00 USD`)**: Activate **Security Command Center Standard tier (`0.00 USD`)** only (`isPremiumTrial=false`; never Premium or Enterprise), and keep `cloudaicompanion.googleapis.com` (`Gemini Cloud Assist`) disabled. Always pass `--location=global --billing-project=<PROJECT_ID>` on `gcloud scc findings list` to route to the SCC V2 API without hitting `core/project` quota errors.
2. **App Hub Service vs. Workload Classification**: Query `gcloud apphub discovered-services list` and `gcloud apphub discovered-workloads list` after enabling `apphub.googleapis.com`. App Hub classifies **Cloud Run Services** (`advisor-api`) and **Cloud SQL Instances** (`advisor-pg18-primary`) as `discoveredServices`, and **Cloud Run Jobs** (`advisor-ingest`, `advisor-synthesize`, `advisor-migrate`) as `discoveredWorkloads`.
3. **Cloud SQL Query Insights Privacy & Dashboard Metric Schema**: Set `insights_config { query_insights_enabled = true, record_application_tags = true, record_client_address = false }`. In `google_monitoring_dashboard` widgets, query `cloudsql.googleapis.com/database/postgresql/insights/aggregate/latencies` on `resource.type="cloudsql_instance_database"` with `ALIGN_DELTA` and `REDUCE_PERCENTILE_95` (never `cloudsql_database` with `insights/latencies`).
