import subprocess

code = '?> get user by id from "/api/users/{id}" or fail with 404\n'
with open("benchmarks/test_intent.sjm", "w", encoding="utf-8") as f:
    f.write(code)

res = subprocess.run([r"E:\sajimora-lang\target\release\sjm.exe", "parse", "benchmarks/test_intent.sjm"], capture_output=True, text=True)
print("Returncode:", res.returncode)
print("Stdout:\n", res.stdout)
print("Stderr:\n", res.stderr)
