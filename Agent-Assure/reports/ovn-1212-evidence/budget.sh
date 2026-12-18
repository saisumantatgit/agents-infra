#!/bin/zsh
D=$HOME/.claude/projects/-Users-saisumanth-vibe-coding-Agents-agent-assure-calibration
cat $D/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d.jsonl $D/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/subagents/*.jsonl | jq -c 'select(.timestamp? and .timestamp >= "2026-12-12T15:35:00" and .message.usage) | {id:.message.id,o:(.message.usage.output_tokens//0),cc:(.message.usage.cache_creation_input_tokens//0)}' | jq -s 'group_by(.id) | map({o:(map(.o)|max), cc:(map(.cc)|max)}) | {msgs:length, output:(map(.o)|add), cache_creation:(map(.cc)|add), new:((map(.o)|add)+(map(.cc)|add))}'
