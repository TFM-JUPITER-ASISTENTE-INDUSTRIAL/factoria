import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  getActiveAlarms,
  getFactoryStatus,
  getMachines,
} from "../api/plantClient";
import type {
  AlarmResponse,
  FactoryStatusResponse,
  MachineResponse,
  MachineViewModel,
} from "../types/plant";
import { buildMachineViewModels } from "../utils/plantStatus";

const DEFAULT_POLL_INTERVAL_MS = 5000;

export interface UsePlantLiveResult {
  factoryStatus: FactoryStatusResponse | null;
  machines: MachineViewModel[];
  activeAlarms: AlarmResponse[];
  isLoading: boolean;
  isRefreshing: boolean;
  isConnected: boolean;
  isPaused: boolean;
  error: string | null;
  lastUpdatedAt: Date | null;
  togglePause: () => void;
  refreshNow: () => void;
}

export function usePlantLive(
  pollIntervalMs: number = DEFAULT_POLL_INTERVAL_MS,
): UsePlantLiveResult {
  const [factoryStatus, setFactoryStatus] =
    useState<FactoryStatusResponse | null>(null);
  const [rawMachines, setRawMachines] = useState<MachineResponse[]>([]);
  const [activeAlarms, setActiveAlarms] = useState<AlarmResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isConnected, setIsConnected] = useState(true);
  const [isPaused, setIsPaused] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdatedAt, setLastUpdatedAt] = useState<Date | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const hasDataRef = useRef(false);

  const fetchSnapshot = useCallback(async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    if (hasDataRef.current) {
      setIsRefreshing(true);
    }

    try {
      const [status, machines, alarms] = await Promise.all([
        getFactoryStatus(controller.signal),
        getMachines(controller.signal),
        getActiveAlarms(controller.signal),
      ]);

      if (controller.signal.aborted) {
        return;
      }

      hasDataRef.current = true;
      setFactoryStatus(status);
      setRawMachines(machines);
      setActiveAlarms(alarms);
      setIsConnected(true);
      setError(null);
      setLastUpdatedAt(new Date());
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return;
      }
      const message =
        err instanceof Error
          ? err.message
          : "No se pudo conectar con plant-api.";
      setIsConnected(false);
      setError(message);
    } finally {
      if (!controller.signal.aborted) {
        setIsLoading(false);
        setIsRefreshing(false);
      }
    }
  }, []);

  useEffect(() => {
    void fetchSnapshot();
    return () => {
      abortRef.current?.abort();
    };
  }, [fetchSnapshot]);

  useEffect(() => {
    if (isPaused) {
      return;
    }
    const timer = window.setInterval(() => {
      void fetchSnapshot();
    }, pollIntervalMs);

    return () => {
      window.clearInterval(timer);
    };
  }, [isPaused, pollIntervalMs, fetchSnapshot]);

  const togglePause = useCallback(() => {
    setIsPaused((prev) => !prev);
  }, []);

  const refreshNow = useCallback(() => {
    void fetchSnapshot();
  }, [fetchSnapshot]);

  const machines = useMemo(
    () => buildMachineViewModels(rawMachines, activeAlarms),
    [rawMachines, activeAlarms],
  );

  return {
    factoryStatus,
    machines,
    activeAlarms,
    isLoading,
    isRefreshing,
    isConnected,
    isPaused,
    error,
    lastUpdatedAt,
    togglePause,
    refreshNow,
  };
}
