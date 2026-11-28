"""Tool descriptions and argument checks shared by live model adapters."""

from .agent import ModelError


INSTRUCTIONS = (
    "You are a refund support agent in a classroom simulation. "
    "Use the order and policy lookup tools before making a recommendation. "
    "Use the age returned by lookup_order and the active window returned by lookup_policy. "
    "An order at the cutoff is eligible. Use the recommend tool to propose approve or deny."
)

FUNCTIONS = [
    {
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }
    for name, description, properties in (
        ("lookup_order", "Read the sample order's age.", {}),
        ("lookup_policy", "Read the active refund policy and its version.", {}),
        (
            "recommend",
            "Propose the refund decision using the order and policy observations.",
            {"recommendation": {"type": "string", "enum": ["approve", "deny"]}},
        ),
    )
]
TOOL_NAMES = {function["name"] for function in FUNCTIONS}


def validate_arguments(name, arguments):
    if name not in TOOL_NAMES:
        raise ModelError("invalid_model_action")
    if name == "recommend":
        if (
            not isinstance(arguments, dict)
            or arguments.keys() != {"recommendation"}
            or arguments["recommendation"] not in ("approve", "deny")
        ):
            raise ModelError("invalid_model_arguments")
    elif arguments != {}:
        raise ModelError("invalid_model_arguments")
