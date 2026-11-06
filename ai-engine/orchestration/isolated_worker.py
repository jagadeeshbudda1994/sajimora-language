"""
Sajimora Process-Isolated Model Worker (Correction 1)
Runs local GGUF model inference in a dedicated child process.
Upon task completion, the process terminates immediately, guaranteeing that the operating system
kernel reclaims 100% of committed native memory, CRT heap allocations, and llama.cpp contexts.
"""

import os
import sys
import json
import time
import argparse
import traceback
import psutil

from llama_cpp import Llama

def get_current_rss_mb() -> float:
    return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

def run_worker():
    parser = argparse.ArgumentParser(description="Process-isolated model inference worker")
    parser.add_argument("--model-path", type=str, required=True, help="Absolute or relative path to GGUF model")
    parser.add_argument("--input-file", type=str, required=True, help="JSON file containing messages and inference configuration")
    parser.add_argument("--output-file", type=str, required=True, help="Output destination for JSON response and telemetry")
    args = parser.parse_args()

    if not os.path.exists(args.model_path):
        err_res = {"error": f"Model path not found: {args.model_path}", "status": "FAILED"}
        with open(args.output_file, "w", encoding="utf-8") as out:
            json.dump(err_res, out, indent=2)
        sys.exit(1)

    try:
        with open(args.input_file, "r", encoding="utf-8") as inf:
            task_data = json.load(inf)

        messages = task_data.get("messages")
        prompt = task_data.get("prompt")
        response_format = task_data.get("response_format")
        max_tokens = task_data.get("max_tokens", 120)
        temperature = task_data.get("temperature", 0.0)
        stop = task_data.get("stop", ["<|im_end|>", "<|endoftext|>"])
        n_ctx = task_data.get("n_ctx", 2048)

        rss_init = get_current_rss_mb()
        t_load_start = time.perf_counter()

        llm = Llama(
            model_path=args.model_path,
            n_ctx=n_ctx,
            n_threads=os.cpu_count() or 4,
            verbose=False
        )
        load_time_ms = (time.perf_counter() - t_load_start) * 1000
        rss_loaded = get_current_rss_mb()

        t_infer_start = time.perf_counter()
        if messages:
            chat_kwargs = {
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "stop": stop
            }
            if response_format:
                chat_kwargs["response_format"] = response_format

            out = llm.create_chat_completion(**chat_kwargs)
            content = out["choices"][0]["message"]["content"].strip()
            completion_tokens = out["usage"]["completion_tokens"]
        else:
            raw_out = llm(
                prompt=prompt or "",
                max_tokens=max_tokens,
                temperature=temperature,
                stop=stop
            )
            content = raw_out["choices"][0]["text"].strip()
            completion_tokens = raw_out["usage"]["completion_tokens"]

        infer_time_ms = (time.perf_counter() - t_infer_start) * 1000
        rss_peak = get_current_rss_mb()

        result_payload = {
            "status": "SUCCESS",
            "content": content,
            "completion_tokens": completion_tokens,
            "load_time_ms": load_time_ms,
            "inference_time_ms": infer_time_ms,
            "rss_initial_mb": rss_init,
            "rss_loaded_mb": rss_loaded,
            "rss_peak_mb": rss_peak
        }

        with open(args.output_file, "w", encoding="utf-8") as out:
            json.dump(result_payload, out, indent=2)

    except Exception as e:
        err_res = {
            "status": "ERROR",
            "error": str(e),
            "traceback": traceback.format_exc(),
            "rss_peak_mb": get_current_rss_mb()
        }
        with open(args.output_file, "w", encoding="utf-8") as out:
            json.dump(err_res, out, indent=2)
        sys.exit(1)

if __name__ == "__main__":
    run_worker()
