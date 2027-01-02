"""The Test panel of the AI page: one test of a model on a source that serves it.

A test runs in the background and outlives the page. The view holds the
running test, why the last one failed, and the stored results
(hub_components/ai.md, "Testing a source").
"""

from fastapi import APIRouter, Depends, HTTPException, status

from neutrino_hub.exceptions import AiTestRefusedError
from neutrino_hub.modules.ai_test.constants import (
    AI_TEST_ENGINE_KINDS,
    AI_TEST_ORIGIN_ENGINE,
)
from neutrino_hub.modules.ai_test.prompts import token_estimates
from neutrino_hub.modules.ai_test.results import read_results, remove_results
from neutrino_hub.modules.ai_test.runner import AiTest
from neutrino_hub.modules.cliproxyapi.ops import serving_engines
from neutrino_hub.modules.cliproxyapi.renderer import engine_provider_id
from neutrino_hub.modules.devices.engine_settings import engine_settings
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import AiTestResultRemove, AiTestStart, AiTestView
from neutrino_hub.web.panel_runtime import PanelRuntime
from neutrino_hub.web.routers.agent.module import device_context

router = APIRouter(
    prefix="/api/hub/ai/test",
    tags=["ai_test"],
    dependencies=[Depends(require_session)],
)


@router.get("", response_model=AiTestView)
def read_tests(runtime: PanelRuntime = Depends(get_runtime)) -> AiTestView:
    """Read the running test, the last failure and the stored results.

    Args:
        runtime: The shared runtime, which runs the test.

    Returns:
        The view, its results newest first.
    """
    return AiTestView(
        **runtime.ai_tests.view(),
        results=read_results(),
        token_estimates=token_estimates(),
    )


@router.post("/start", response_model=AiTestView)
def start_test(
    request: AiTestStart, runtime: PanelRuntime = Depends(get_runtime)
) -> AiTestView:
    """Start a test on one source.

    Args:
        request: The model, the source and what to measure.
        runtime: The shared runtime, which runs the test.

    Returns:
        The view, with the running test.

    Raises:
        HTTPException: 400 ``ai_test_source_unknown {model, source}`` when
            the source does not serve the model now, 400
            ``ai_test_kind_unsupported {kind}`` for a kind an engine alone
            has, and 409 ``ai_test_running`` while a test runs.
    """
    test = _test_of(runtime, request)
    if test is None:
        raise _refused(
            "ai_test_source_unknown", model=request.model, source=request.source_id
        )
    for kind in AI_TEST_ENGINE_KINDS:
        if kind in request.kinds and not test.is_engine:
            raise _refused("ai_test_kind_unsupported", kind=kind)
    try:
        runtime.ai_tests.begin(test)
    except AiTestRefusedError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": error.code, "params": error.params},
        ) from error
    return read_tests(runtime)


@router.post("/stop", response_model=AiTestView)
def stop_test(runtime: PanelRuntime = Depends(get_runtime)) -> AiTestView:
    """End the running test with no result.

    Args:
        runtime: The shared runtime, which runs the test.

    Returns:
        The view.
    """
    runtime.ai_tests.cancel()
    return read_tests(runtime)


@router.post("/result/remove", response_model=AiTestView)
def remove_test_results(
    request: AiTestResultRemove, runtime: PanelRuntime = Depends(get_runtime)
) -> AiTestView:
    """Delete stored results; an id that is not stored is passed over.

    Args:
        request: The results' ids.
        runtime: The shared runtime, which runs the test.

    Returns:
        The view.
    """
    remove_results(request.result_ids)
    return read_tests(runtime)


def _test_of(runtime: PanelRuntime, request: AiTestStart) -> "AiTest | None":
    """The test a request asks for; None when the source does not serve the model now."""
    view = runtime.model_view()
    rows = view["cloud"] + view["engine"]
    row = next((entry for entry in rows if entry["model"] == request.model), None)
    if row is None:
        return None
    for source in row["sources"]:
        if source["id"] == request.source_id:
            return AiTest(
                model=request.model,
                source={
                    "origin": source["origin"],
                    "id": source["id"],
                    "name": source["name"],
                    "account_label": source["account_label"],
                    "module": "",
                },
                kinds=list(request.kinds),
            )
    serving = {
        engine_provider_id(engine["module"], engine["device_id"])
        for engine in serving_engines()
        if request.model in engine["models"]
    }
    for machine in row.get("machines", []):
        source_id = engine_provider_id(machine["module"], machine["device_id"])
        if source_id == request.source_id and source_id in serving:
            return _engine_test(runtime, request, machine, source_id)
    return None


def _engine_test(
    runtime: PanelRuntime, request: AiTestStart, machine: dict, source_id: str
) -> AiTest:
    """A test on a machine's engine, with the settings the engine has now."""
    context = device_context(runtime, machine["module"], machine["device_id"])
    metrics = runtime.device_metrics.get(context.key) or {}
    lengths = (machine["setting_context_length"], machine["trained_context_length"])
    return AiTest(
        model=request.model,
        source={
            "origin": AI_TEST_ORIGIN_ENGINE,
            "id": source_id,
            "name": machine["name"],
            "account_label": "",
            "module": machine["module"],
        },
        kinds=list(request.kinds),
        context_length=min((length for length in lengths if length), default=0),
        settings=engine_settings(
            machine["module"],
            version=str(context.details.get("version", "") or ""),
            stored=context.config,
            gpus=[gpu for gpu in metrics.get("gpus") or [] if isinstance(gpu, dict)],
        ),
    )


def _refused(code: str, **params) -> HTTPException:
    """One 400 with its code and what the wording names."""
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={"code": code, "params": params},
    )
