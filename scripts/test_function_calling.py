import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

model = os.environ["GEMINI_MODEL"]


def get_cart_total(quantity: int, price: int):
    return quantity * price


declaration = types.FunctionDeclaration(
    name="get_cart_total",
    description="Calculate the total price of food items.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "quantity": {"type": "integer"},
            "price": {"type": "integer"}
        },
        "required": ["quantity", "price"]
    }
)

config = types.GenerateContentConfig(
    tools=[
        types.Tool(
            function_declarations=[declaration]
        )
    ],
    automatic_function_calling=(
        types.AutomaticFunctionCallingConfig(
            disable=True
        )
    )
)

history = [
    types.Content(
        role="user",
        parts=[
            types.Part.from_text(
                text="What is the total for 3 items costing Rs 250 each?"
            )
        ]
    )
]

response = client.models.generate_content(
    model=model,
    contents=history,
    config=config
)

history.append(response.candidates[0].content)

for call in response.function_calls or []:

    print("Function:", call.name)
    print("Arguments:", call.args)

    if call.name == "get_cart_total":

        result = get_cart_total(**call.args)

        history.append(
            types.Content(
                role="user",
                parts=[
                    types.Part.from_function_response(
                        name=call.name,
                        response={"total": result}
                    )
                ]
            )
        )

final_response = client.models.generate_content(
    model=model,
    contents=history,
    config=config
)

print(final_response.text)
