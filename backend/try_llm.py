from app.llm import ask_llm,LLMError

try:
    print(ask_llm("Reply with exactly one word: ready"))
    print(ask_llm(
        "write a Postgresql query that counts the rows in a table named customers",
        system="You write SQL. Reply with only the SQL,with no explaination and no code frences."
    ))

except LLMError as e:
    print("LLM problem: ",e)