"""Fixed values of the ai_test module: what each test sends, and its limits.

The numbers a result shows are defined in hub_components/ai.md, "Testing a
source"; two results are comparable while these values are the same.
"""

# What a test measures, in the order it runs.
AI_TEST_KIND_SPEED = "speed"
AI_TEST_KIND_TOOL_CALLS = "tool_calls"
AI_TEST_KIND_PARALLEL = "parallel"
AI_TEST_KINDS = (AI_TEST_KIND_SPEED, AI_TEST_KIND_TOOL_CALLS, AI_TEST_KIND_PARALLEL)
# The step before the kinds, one short request.
AI_TEST_STEP_REQUEST = "request"
# The kinds an engine alone has.
AI_TEST_ENGINE_KINDS = (AI_TEST_KIND_PARALLEL,)

AI_TEST_FIRST_ANSWER_TOKENS = 64
AI_TEST_SPEED_ROUNDS = 3
AI_TEST_SPEED_PROMPT_TOKENS = 8000
AI_TEST_SPEED_ANSWER_TOKENS = 256
# Where a speed request to an account or a provider ends: its answer of about
# 550 tokens, and thoughts the source counts and does not send.
AI_TEST_SPEED_ACCOUNT_LIMIT_TOKENS = 2816
AI_TEST_TOOL_ANSWER_TOKENS = 2048
# How many requests each round of the parallel test sends at once.
AI_TEST_PARALLEL_AGENTS = (1, 2, 4)
AI_TEST_PARALLEL_PROMPT_TOKENS = 1000
AI_TEST_PARALLEL_ANSWER_TOKENS = 128
# The share of an engine's context a prompt may fill. The rest covers a
# tokenizer that counts more than the estimate.
AI_TEST_CONTEXT_SHARE = 0.75
# What the estimate counts for the answer of one tool question.
AI_TEST_TOOL_ANSWER_ESTIMATE = 200

# The longest one request may take. The first one also loads an engine's model.
AI_TEST_REQUEST_TIMEOUT_S = 600
# How much of a source's refusal a failure keeps.
AI_TEST_DETAIL_CHARS = 300
# How often the prefix of a test that ended is tried to be taken away again.
AI_TEST_UNMARK_RETRY_S = 5
# How long the panel's stop waits for a running test.
AI_TEST_STOP_WAIT_S = 5

# Every stored result, newest first.
AI_TEST_RESULTS_RELATIVE = "cliproxyapi/ai_tests.json"
AI_TEST_RESULTS_KEPT = 50

# Where a tested model is served.
AI_TEST_ORIGIN_ENGINE = "engine"
