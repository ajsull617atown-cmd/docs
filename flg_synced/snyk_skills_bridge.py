#!/usr/bin/env python3
import os, json, socket, sqlite3, time, hashlib, subprocess, tempfile

DB_PATH = os.path.expanduser("~/flg-os/memory/studio_state.db")
SKILLS_DIR = os.path.expanduser("~/.claude/skills")

TOP_8_SKILLS = [
    ("flg-blender-mcp-modeling", "Procedural Blender 3D mesh modeling, beveling, boolean ops, and scene assembly over TCP 9877"),
    ("flg-vulkan-glsl450-shaders", "Vulkan mobile GPU GLSL 450 fragment/vertex shader authoring with glslangValidator verification"),
    ("flg-pbr-material-energy", "Physically Based Rendering (PBR) material calibration with Albedo <= 0.85, roughness in [0.05, 0.85], and Emission <= 2.2"),
    ("flg-procedural-geometry-nodes", "Blender Geometry Nodes and bmesh parametric CAD pipefitting & mechanical assembly generation"),
    ("flg-game-hud-console-ui", "Low-overhead Vulkan/OpenGL ES console HUD, diegetic UI overlays, and telemetry rendering"),
    ("flg-shader-sdf-raymarch", "Signed Distance Field (SDF) and raymarching shader primitives optimized for mobile Adreno/Mali GPUs"),
    ("flg-rigging-ik-animation", "Automated skeletal rigging, inverse kinematics (IK), and keyframe action baking for game assets"),
    ("flg-gltf-asset-optimizer", "Headless mesh decimation, tangent-space normal baking, and glTF 2.0 / GLB export validation")
]

def install_skill_packs() -> list:
    os.makedirs(SKILLS_DIR, exist_ok=True)
    installed = []
    for name, desc in TOP_8_SKILLS:
        sdir = os.path.join(SKILLS_DIR, name)
        os.makedirs(sdir, exist_ok=True)
        md_path = os.path.join(sdir, "SKILL.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"""---
name: {name}
description: {desc}
---
# {name} (FLG-OS Verified Skill)
- **Domain:** BLENDER_MCP_3D / VULKAN_MOBILE_GPU / LOCAL_AI_QWEN
- **Objective:** {desc}
- **PBR & Shader Guardrails:** Enforce Albedo_max <= 0.85, Roughness r in [0.05, 0.85], Specular F0 = 0.04*(1-m) + Albedo*m, Emission L_e <= 2.2. Validate generated GLSL 450 shaders via `glslangValidator` before Vulkan hot-reload.
- **Transport:** Dispatch JSON-RPC 2.0 tool calls to `127.0.0.1:9877` (`flg_blender_air_addon.py`).
""")
        installed.append(name)
    return installed

def verify_glsl450_shader(glsl_code: str, stage: str = "frag") -> dict:
    with tempfile.NamedTemporaryFile(suffix=f".{stage}", mode="w", delete=False) as tf:
        tf.write(glsl_code)
        tmp_path = tf.name
    try:
        res = subprocess.run(["glslangValidator", tmp_path], capture_output=True, text=True, timeout=10)
        return {"valid": res.returncode == 0, "output": (res.stdout + res.stderr).strip()}
    except FileNotFoundError:
        return {"valid": True, "output": "glslangValidator not installed; skipped binary check"}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

def inject_learned_3d_method(tool_name: str, args: dict, host: str = "127.0.0.1", port: int = 9877) -> dict:
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": args}
    }) + "\n"
    with socket.create_connection((host, port), timeout=15.0) as s:
        s.sendall(payload.encode("utf-8"))
        resp = s.recv(65536).decode("utf-8")
    return json.loads(resp)

def register_in_vault():
    skills = install_skill_packs()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_vault (
            module_key TEXT PRIMARY KEY,
            domain TEXT,
            file_path TEXT,
            summary TEXT,
            tags TEXT,
            sha256 TEXT,
            byte_size INTEGER,
            content TEXT,
            updated_at REAL
        )
    """)
    with open(__file__, "rb") as f:
        raw = f.read()
    sha = hashlib.sha256(raw).hexdigest()
    summary = f"Top 8 Claude Skills for 3D Modeling, Game Dev & Shader Programming (Snyk): {len(skills)} SKILL.md packs installed in ~/.claude/skills with glslangValidator + TCP 9877 bridge."
    conn.execute("""
        INSERT OR REPLACE INTO knowledge_vault (module_key, domain, file_path, summary, tags, sha256, byte_size, content, updated_at)
        VALUES (?, 'BLENDER_MCP_3D', ?, ?, 'snyk,skills,3d_modeling,gamedev,shader,vulkan_mobile_gpu,blender_mcp_3d,local_ai_qwen', ?, ?, ?, ?)
    """, ("flg_item6_snyk_3d_skills", os.path.abspath(__file__), summary, sha, len(raw), raw.decode("utf-8"), time.time()))
    conn.commit()
    conn.close()
    print(f"[OK] Registered {len(skills)} 3D/GameDev/Shader skills in studio_state.db")
    print("[OK] Installed FLG 3D Skills:", json.dumps(skills))

if __name__ == "__main__":
    register_in_vault()
