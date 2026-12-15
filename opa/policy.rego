package dasef.authz

import rego.v1

default allow := false

# OPA is a policy decision point. It does not authenticate the caller.
# The orchestrator supplies agent identity; the authorization service
# independently checks grants. In production, bind identity to verified
# workload credentials rather than trusting application-supplied labels.

allow if {
    input.agent == "research-agent"
    input.action == "read"
    input.resource == "employee-record"
    valid_request_context
}

allow if {
    input.agent == "analysis-agent"
    input.action == "read"
    input.resource == "employee-record"
    valid_request_context
}

allow if {
    input.agent == "execution-agent"
    input.action == "update"
    input.resource == "employee-record"
    valid_request_context
}

valid_request_context if {
    is_string(input.resource_id)
    regex.match("^[0-9]{1,8}$", input.resource_id)
    is_string(input.context.request_id)
    count(input.context.request_id) > 0
}
