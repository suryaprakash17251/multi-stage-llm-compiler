import time, logging
from backend.schemas import PipelineResult, PipelineMetrics
from backend.pipeline.stage1_intent   import extract_intent
from backend.pipeline.stage2_design   import generate_system_design
from backend.pipeline.stage3_schema   import generate_schemas
from backend.pipeline.stage4_refine   import refine_schemas
from backend.pipeline.stage5_validate import validate_schemas
from backend.pipeline.repair          import repair_schemas
from backend.runtime.executor         import execute_runtime
from backend.pipeline.llm             import reset_token_usage, get_cost_estimate

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def run_pipeline(prompt: str) -> PipelineResult:
    start = time.time()
    timings, repair_log = {}, []
    reset_token_usage()

    logger.info(f"PIPELINE START: '{prompt[:80]}'")

    t = time.time(); intent = extract_intent(prompt)
    timings["stage1_intent_ms"] = int((time.time()-t)*1000)

    t = time.time(); design = generate_system_design(intent)
    timings["stage2_design_ms"] = int((time.time()-t)*1000)

    t = time.time(); raw_schemas = generate_schemas(intent, design)
    timings["stage3_schema_ms"] = int((time.time()-t)*1000)
    if raw_schemas is None:
        raise ValueError("Stage 3 returned None — schema generation failed")
    
    t = time.time(); refined = refine_schemas(raw_schemas)
    timings["stage4_refine_ms"] = int((time.time()-t)*1000)
    if refined is None:
        raise ValueError("Stage 4 returned None — refinement failed")

    t = time.time()
    final, errors_found, errors_fixed, retries = refined, 0, 0, 0
    for round_num in range(3):
        errors = validate_schemas(final)
        if not errors: break
        errors_found += len(errors)
        final, round_log = repair_schemas(final, errors)
        repair_log.extend(round_log)
        errors_fixed += len(errors)
        retries += 1
    remaining_errors = validate_schemas(final)
    timings["stage5_validate_repair_ms"] = int((time.time()-t)*1000)

    t = time.time(); execution = execute_runtime(final)
    timings["runtime_ms"] = int((time.time()-t)*1000)

    total_ms = int((time.time()-start)*1000)
    logger.info(f"DONE in {total_ms}ms | retries={retries} | cost≈${get_cost_estimate():.4f}")

    return PipelineResult(
        intent=intent, design=design, schemas=final,
        validation_errors=remaining_errors, execution=execution,
        metrics=PipelineMetrics(
            total_ms=total_ms, retries=retries, stage_timings=timings,
            validation_errors_found=errors_found, validation_errors_fixed=errors_fixed,
            cost_estimate_usd=round(get_cost_estimate(), 6)
        ),
        repair_log=repair_log,
    )