/**
 * usePreview — subscribes to project config changes and fires POST /api/preview
 * (debounced 800ms). Updates previewStore with results.
 *
 * Call once at the top of Editor.tsx.
 */

import { useEffect, useRef, useState } from 'react';
import { useProjectStore } from '../store/projectStore';
import { usePreviewStore } from '../store/previewStore';
import { previewModel, generateModel } from '../api/endpoints';
import { toFriendlyError } from '../utils/errorUtils';

// ── usePreview ─────────────────────────────────────────────────────────────

export function usePreview(): void {
  const config     = useProjectStore(s => s.config);
  const setMetrics = usePreviewStore(s => s.setMetrics);
  const setLoading = usePreviewStore(s => s.setLoading);
  const setError   = usePreviewStore(s => s.setError);

  // Incremented on every config change to discard stale responses
  const reqIdRef = useRef(0);

  useEffect(() => {
    const reqId = ++reqIdRef.current;

    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const metrics = await previewModel(config);
        // Ignore if a newer request has been issued
        if (reqId === reqIdRef.current) {
          setMetrics(metrics);
        }
      } catch (err) {
        if (reqId === reqIdRef.current) {
          setError(toFriendlyError(err));
        }
      }
    }, 800);

    return () => clearTimeout(timer);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [config]);
}

// ── useGenerate ───────────────────────────────────────────────────────────

export function useGenerate() {
  const config = useProjectStore(s => s.config);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const [generateSuccess, setGenerateSuccess] = useState(false);

  const generate = async () => {
    setIsGenerating(true);
    setGenerateError(null);
    setGenerateSuccess(false);
    try {
      await generateModel(config);
      setGenerateSuccess(true);
    } catch (err) {
      setGenerateError(toFriendlyError(err));
    } finally {
      setIsGenerating(false);
    }
  };

  const clearGenerateError = () => setGenerateError(null);

  return { generate, isGenerating, generateError, generateSuccess, clearGenerateError };
}
