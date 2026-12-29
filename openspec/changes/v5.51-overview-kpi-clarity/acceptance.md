# Overview KPI clarity

## Work tokens

WHEN the selected usage range has fresh input, output, and cached tokens,
THEN the "At a glance" token KPI shows fresh input plus output and labels
the value `work tokens`.

WHEN cache volume changes without changing fresh input or output,
THEN the "At a glance" work-token KPI remains the same.

## Range

WHEN the dashboard renders with the default usage range,
THEN the "At a glance" heading identifies `30d`.

WHEN the user selects `7d` or `All`,
THEN the heading identifies that selected range and the KPI values use it.

## Other usage views

WHEN the Overview KPI changes,
THEN Usage Analytics still exposes the total including cache and the cost
calculation remains scoped to the selected range.
