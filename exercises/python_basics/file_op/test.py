import json

f = open("data.json", "r", encoding="utf-8")
data = json.load(f)

success_num = 0
total_steps = 0
total_tasks = 0

for item in data:
    if item["success"]:
        success_num += 1
    total_steps += item["steps"]
    total_tasks += 1

print("Success number:", success_num)
print("Total steps:", total_steps)
print("Average steps:", total_steps / total_tasks)

w = open("result.txt", "w", encoding="utf-8")
w.write("Success number: " + str(success_num) + "\n")
w.write("Total steps: " + str(total_steps) + "\n")
w.write("Average steps: " + str(total_steps / total_tasks) + "\n")




