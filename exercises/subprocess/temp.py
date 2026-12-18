import subprocess

result = subprocess.run(
    ["git", "--version"],
    capture_output=True,
    text=True
)

print(result.args)
print(result.returncode)
print(result.stdout)
print(result.stderr)