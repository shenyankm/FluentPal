"use client";

import { useEffect, useState } from "react";

import { currentUser, getToken } from "@/lib/api";
import type { User } from "@/types/api";

type CurrentUserState = {
  user: User | null;
  loading: boolean;
  error: string | null;
};

export function useCurrentUser(): CurrentUserState {
  const [state, setState] = useState<CurrentUserState>({ user: null, loading: true, error: null });

  useEffect(() => {
    if (!getToken()) {
      setState({ user: null, loading: false, error: null });
      return;
    }

    let active = true;
    setState({ user: null, loading: true, error: null });

    currentUser()
      .then((user) => {
        if (active) {
          setState({ user, loading: false, error: null });
        }
      })
      .catch((err) => {
        if (active) {
          setState({
            user: null,
            loading: false,
            error: err instanceof Error ? err.message : "auth_failed",
          });
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return state;
}
