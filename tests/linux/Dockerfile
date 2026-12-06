# A Linux machine for playing the scenarios: Debian, dash as sh, git, python3, node, Claude Code.
# No credential is ever put in this image. The login token is given to a container at run time
# only, by name:   docker run --rm -e CLAUDE_CODE_OAUTH_TOKEN ...
FROM node:22-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git python3 ca-certificates \
    && rm -rf /var/lib/apt/lists/* && npm install -g @anthropic-ai/claude-code@2.1.337 >/dev/null 2>&1
RUN useradd -m tester
USER tester
WORKDIR /home/tester
