FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    USE_PLAYWRIGHT_CHROMIUM=1 \
    USE_XTTS=1 \
    COQUI_TOS_AGREED=1 \
    TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1

# 1. Core system tools, FFmpeg, audio libs, Arabic/Emoji fonts & GitHub CLI (gh)
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
      ffmpeg libsndfile1 fontconfig fonts-noto-core fonts-noto-color-emoji \
      git curl ca-certificates gnupg libatomic1 \
    && mkdir -p -m 755 /etc/apt/keyrings \
    && curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
       | tee /etc/apt/keyrings/githubcli-archive-keyring.gpg > /dev/null \
    && chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages/githubcli-archive-keyring.gpg stable main" > /dev/null \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
       > /etc/apt/sources.list.d/github-cli.list \
    && apt-get update -qq && apt-get install -y -qq gh \
    && rm -rf /var/lib/apt/lists/*

# 2. Bake project custom fonts permanently
COPY fonts/ /usr/local/share/fonts/custom/
RUN fc-cache -f

# 3. Bake Python requirements + PyTorch CPU + XTTS-v2
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir coqui-tts "transformers<4.50" soundfile \
    && rm -f /tmp/requirements.txt

# 4. Bake Playwright Chromium in a fixed global path
RUN playwright install --with-deps chromium \
    && chmod -R a+rx /ms-playwright \
    && rm -rf /var/lib/apt/lists/*

# 5. Allow git operations on mounted GitHub Actions workspace
RUN git config --global --add safe.directory '*'
