import asyncio
import wave
from pathlib import Path
from threading import Lock

import numpy as np

from app.config import settings

_PIPELINE = None
_PIPELINE_LOCK = Lock()


def _mock_synthesize(text: str, style_code: str, file_name: str) -> tuple[str, int, int]:
    """生成模拟音频文件，用于本地联调和回退场景。"""
    audio_dir = Path(settings.audio_dir)
    audio_dir.mkdir(parents=True, exist_ok=True)
    target = audio_dir / file_name
    content = f"mock-audio|style={style_code}|text={text[:100]}".encode("utf-8")
    target.write_bytes(content)
    file_size = target.stat().st_size
    duration_ms = max(1000, len(text) * 40)
    return str(target).replace("\\", "/"), file_size, duration_ms


def _load_qwen_pipeline():
    """懒加载并返回全局复用的 Qwen TTS 推理管道。"""
    global _PIPELINE
    if _PIPELINE is not None:
        return _PIPELINE
    with _PIPELINE_LOCK:
        if _PIPELINE is not None:
            return _PIPELINE
        from transformers import pipeline

        device = settings.qwen_device
        if device.lower() == "cpu":
            device = "cpu"
        _PIPELINE = pipeline(
            task="text-to-audio",
            model=settings.qwen_model_name,
            device=device,
            trust_remote_code=True,
        )
    return _PIPELINE


def _write_wav(audio: np.ndarray, sampling_rate: int, target: Path) -> None:
    """将归一化后的单声道波形写入 WAV 文件。"""
    target.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(audio).squeeze()
    if arr.ndim > 1:
        arr = arr[:, 0]
    if arr.size == 0:
        raise ValueError("empty audio output from model")
    arr = np.clip(arr, -1.0, 1.0)
    int16_audio = (arr * 32767.0).astype(np.int16)

    with wave.open(str(target), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sampling_rate))
        wf.writeframes(int16_audio.tobytes())


def _extract_audio(result) -> tuple[np.ndarray, int]:
    """从模型输出中提取音频数组和采样率。"""
    if isinstance(result, dict):
        if "audio" in result:
            audio = result["audio"]
        elif "audios" in result and result["audios"]:
            audio = result["audios"][0]
        else:
            raise ValueError("invalid model output: audio missing")
        sample_rate = int(result.get("sampling_rate", 24000))
        return np.asarray(audio), sample_rate
    if isinstance(result, tuple) and len(result) == 2:
        audio, sample_rate = result
        return np.asarray(audio), int(sample_rate)
    raise ValueError("unsupported model output format")


def _qwen_synthesize(text: str, style_code: str, file_name: str, fmt: str) -> tuple[str, int, int]:
    """执行 Qwen 真实推理，并将结果保存为 WAV 文件。"""
    if fmt.lower() != "wav":
        raise ValueError("real qwen engine currently supports wav only")
    tts_pipeline = _load_qwen_pipeline()

    try:
        result = tts_pipeline(
            text,
            generate_kwargs={"speaker": style_code, "style": style_code},
        )
    except TypeError:
        result = tts_pipeline(text)

    audio, sampling_rate = _extract_audio(result)
    audio_dir = Path(settings.audio_dir)
    target = audio_dir / file_name
    _write_wav(audio, sampling_rate, target)
    file_size = target.stat().st_size
    duration_ms = int((len(np.asarray(audio).squeeze()) / max(sampling_rate, 1)) * 1000)
    return str(target).replace("\\", "/"), file_size, max(duration_ms, 1)


async def synthesize(text: str, style_code: str, file_name: str, fmt: str) -> tuple[str, int, int]:
    """按配置选择引擎进行语音合成，并支持失败回退。"""
    if settings.tts_engine.lower() == "mock":
        return await asyncio.to_thread(_mock_synthesize, text, style_code, file_name)

    if settings.tts_engine.lower() != "qwen":
        raise ValueError(f"unsupported tts engine: {settings.tts_engine}")

    try:
        return await asyncio.to_thread(_qwen_synthesize, text, style_code, file_name, fmt)
    except Exception:
        if settings.qwen_fallback_to_mock:
            return await asyncio.to_thread(_mock_synthesize, text, style_code, file_name)
        raise
