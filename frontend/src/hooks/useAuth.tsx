import React, { createContext, useContext, useState, useEffect } from "react";
import { User, TokenResponse } from "../api/types";
import { apiLogin, apiGetMe } from "../api";

interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<TokenResponse>;
  logout: () => void;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("cv_screener_token"));
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem("cv_screener_user");
    return saved ? JSON.parse(saved) : null;
  });
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    async function verifyUser() {
      if (token) {
        try {
          const freshUser = await apiGetMe();
          setUser(freshUser);
          localStorage.setItem("cv_screener_user", JSON.stringify(freshUser));
        } catch {
          logout();
        }
      }
      setIsLoading(false);
    }
    verifyUser();
  }, [token]);

  const login = async (email: string, password: string) => {
    const res = await apiLogin(email, password);
    setToken(res.access_token);
    setUser(res.user);
    localStorage.setItem("cv_screener_token", res.access_token);
    localStorage.setItem("cv_screener_user", JSON.stringify(res.user));
    return res;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem("cv_screener_token");
    localStorage.removeItem("cv_screener_user");
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isLoading,
        login,
        logout,
        isAuthenticated: !!token,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};
