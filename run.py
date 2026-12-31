import hashlib, os, subprocess, sys, tempfile, time

# Makes a one-time key, waits for a bundle locked to that key, then runs it.
remote, work = os.environ["REMOTE"], os.path.abspath(sys.argv[1])
t = tempfile.mkdtemp()
quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def sh(c, **k):
    return subprocess.run(["bash", "-c", c], cwd=t, **quiet, **k).returncode


assert sh("openssl genrsa -out key 3072 && mkdir h && openssl rsa -in key -pubout -out h/pub.pem") == 0
name = hashlib.sha256(open(t + "/h/pub.pem", "rb").read()).hexdigest()[:16]
git = "git config user.name 'github-actions[bot]' && git config user.email '41898282+github-actions[bot]@users.noreply.github.com'"
assert sh(f"cd h && git init -q -b hello && {git} && git add -A && git commit -qm Hello && git push -qf \"$REMOTE\" hello") == 0
print("ready", flush=True)
for _ in range(90):
    if sh(f"rm -rf p && git clone -q --depth 1 -b bundle-{name} \"$REMOTE\" p") == 0:
        break
    time.sleep(10)
else:
    sys.exit("no bundle came")
assert sh("openssl pkeyutl -decrypt -inkey key -pkeyopt rsa_padding_mode:oaep -in p/k -out s && mkdir b && "
          "openssl enc -d -aes-256-cbc -pbkdf2 -pass file:s -in p/b | tar xzf - -C b && rm -f key s") == 0
print("started", flush=True)
env = {k: v for k, v in os.environ.items() if k != "REMOTE"}
sys.exit(subprocess.run([sys.executable, t + "/b/job.py", work], env=env, stderr=subprocess.DEVNULL).returncode)
