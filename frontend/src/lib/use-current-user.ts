"use client";

import { useEffect, useState } from "react";

import { getToken, me } from "@/lib/api";
import type { User } from "@/types/api";

export type CurrentUserState =
  | { status: "loading"; user: null }
  | { status: "ready"; user: User }
  | { status: "unauthenticated"; user: null }
  | { status: "error"; user: null };

const initialState: CurrentUserState = { status: "loading", user: null };

function isUnauthenticatedError(message: string): boolean {
  const lower = message.toLowerCase();
  return lower.includes("missing_token") || lower.includes("invalid_token") || lower.includes("user_not_found") || lower.includes("401");
}

export function useCurrentUser(): CurrentUserState {
  const [state, setState] = useState<CurrentUserState>(initialState);

  useEffect(() => {
    let cancelled = false;

    if (!getToken()) {
      setState({ status: "unauthenticated", user: null });
      return () => {
        cancelled = true;
      };
    }

    me()
      .then((user) => {
        if (!cancelled) {
          setState({ status: "ready", user });
        }
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return;
        }
        const message = error instanceof Error ? error.message : String(error);
        if (isUnauthenticatedError(message)) {
          setState({ status: "unauthenticated", user: null });
        } else {
          setState({ status: "error", user: null });
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return state;
}
