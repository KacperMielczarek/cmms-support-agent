# Preventive maintenance (PM) plans

A PM plan creates work orders automatically for an asset.

## Plan types
- **Calendar-based** – every N days, weeks or months (for example every 3 months).
- **Meter-based** – when a meter reading reaches a value (for example every 500 operating hours).

## When are work orders generated?
Calendar-based work orders are created **7 days before** the due date by default. You can change the lead time in the plan settings.

## PM work orders are not created
Check that:
1. The plan status is **Active** (paused plans do not generate work orders).
2. The plan has a start date in the past or today.
3. For meter-based plans, new meter readings are being entered.

## Changing a plan
Changes to a plan apply only to future work orders. Already generated work orders are not changed.
