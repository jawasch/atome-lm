"""
pre_build.py — PlatformIO pre-build hook for Atome ESP32 firmware.

Copies the right model blob into main/model.atome before CMake/idf.py
embeds it into the firmware binary via EMBED_FILES. This mirrors what
atome.sh does for the raw ESP-IDF workflow.

  nodemcu32-wroom / any non-toy env -> main/model_full.atome (944K weights)
  nodemcu32-toy                     -> main/model_toy.atome  (20K weights)
"""
Import("env")
import os
import shutil

env_name = env["PIOENV"]
main_dir = os.path.join(env.subst("$PROJECT_DIR"), "main")

blob = "model_toy.atome" if "toy" in env_name else "model_full.atome"
src = os.path.join(main_dir, blob)
dst = os.path.join(main_dir, "model.atome")

if not os.path.exists(src):
    raise FileNotFoundError(
        f"[atome] source blob not found: {src}\n"
        "Make sure you are running from hardware/esp32-wroom32/firmware/"
    )

if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src):
    shutil.copy2(src, dst)

print(f"[atome] {blob} -> main/model.atome  ({os.path.getsize(dst):,} bytes)")
