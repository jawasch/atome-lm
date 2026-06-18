"""
pre_build.py — PlatformIO pre-build hook for Atome ESP32 firmware.

Copies the right model blob into main/model.atome and generates the
companion main/model.atome.S assembly stub that embeds it via .incbin.
The .S file is listed directly in main/CMakeLists.txt SRCS so PlatformIO
finds it as a normal source — avoiding the cmake build-dir path collision
that occurs with EMBED_FILES.

Profile → source blob mapping:
  nodemcu32-wroom  (ATOME_PROFILE=wroom) -> model_ha.atome   (60K HA model)
  nodemcu32-toy    (ATOME_PROFILE=toy)   -> model_toy.atome  (20K toy model)
  anything else    (ATOME_PROFILE=full)  -> model_full.atome (944K TinyStories)

IMPORTANT: The blob's architecture (d_model/n_layers/d_head) must match the
compile-time constants set in CMakeLists.txt for the same profile, or the
firmware will fail to parse the model at boot.
"""
Import("env")
import os
import shutil

env_name = env["PIOENV"]
main_dir = os.path.join(env.subst("$PROJECT_DIR"), "main")

if "toy" in env_name:
    blob = "model_toy.atome"
elif "wroom" in env_name:
    blob = "model_ha.atome"
else:
    blob = "model_full.atome"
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

# Generate the assembly stub that embeds the blob via .incbin.
# Regenerate whenever model.atome changes (size check suffices since the
# blob path is the same regardless of which profile is active).
s_file = os.path.join(main_dir, "model.atome.S")
if not os.path.exists(s_file) or os.path.getsize(s_file) == 0 or \
        os.path.getmtime(dst) > os.path.getmtime(s_file):
    abs_dst = os.path.abspath(dst)
    asm = (
        "    .section .rodata.embedded\n"
        "    .align 4\n"
        "    .global _binary_model_atome_start\n"
        "_binary_model_atome_start:\n"
        f"    .incbin \"{abs_dst}\"\n"
        "_binary_model_atome_end:\n"
        "    .global _binary_model_atome_end\n"
    )
    with open(s_file, "w") as f:
        f.write(asm)
    print(f"[atome] generated main/model.atome.S  ({os.path.getsize(s_file)} bytes)")
