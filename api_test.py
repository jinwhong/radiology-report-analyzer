from openai import OpenAI
client = OpenAI(api_key="***REMOVED***")

result = client.responses.create(
    model="gpt-5",
    input="Write a haiku about code.",
    reasoning={ "effort": "minimal" },
    text={ "verbosity": "low" },
)

print(result.output_text)
