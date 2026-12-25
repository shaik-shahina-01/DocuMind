from backend.answer_generator import answer_question


print("\n========== DOCUMIND AI ==========")

question = input("\nAsk your document a question: ")

answer = answer_question(question)

print("\n========== ANSWER ==========")

print(answer)