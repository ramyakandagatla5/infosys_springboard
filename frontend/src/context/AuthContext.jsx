import React, { createContext, useContext, useState, useEffect } from 'react';
import { api, getAuthToken, setAuthToken, removeAuthToken } from '../services/api';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchUserAccount = async () => {
    try {
      const acc = await api.getAccount();
      setUser((prev) => ({ ...(prev || {}), ...acc, token: getAuthToken() }));
      return acc;
    } catch {
      return null;
    }
  };

  const fetchUserProfile = async () => {
    try {
      const p = await api.getProfile();
      setProfile(p);
      return p;
    } catch {
      setProfile(null);
      return null;
    }
  };

  useEffect(() => {
    const token = getAuthToken();
    if (token) {
      setUser({ token });
      Promise.all([fetchUserAccount(), fetchUserProfile()]).finally(() => setLoading(false));
    } else {
      setLoading(false);
    }

    const handleUnauthorized = () => {
      setUser(null);
      setProfile(null);
    };

    window.addEventListener('auth:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('auth:unauthorized', handleUnauthorized);
  }, []);

  const login = async (identifier, password) => {
    const res = await api.login({ identifier, password });
    setAuthToken(res.access_token);
    const userInfo = res.user || {};
    setUser({
      id: userInfo.id,
      email: userInfo.email || identifier,
      full_name: userInfo.full_name || res.full_name || null,
      username: userInfo.username || null,
      token: res.access_token
    });
    await fetchUserProfile();
    return res;
  };

  const register = async ({ fullName, username, email, password, confirmPassword }) => {
    await api.register({
      full_name: fullName,
      username: username || undefined,
      email,
      password,
      confirm_password: confirmPassword
    });
    return login(email, password);
  };

  const logout = async () => {
    try {
      await api.logout();
    } catch { }
    removeAuthToken();
    setUser(null);
    setProfile(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        loading,
        login,
        register,
        logout,
        refreshProfile: async () => {
          await Promise.all([fetchUserAccount(), fetchUserProfile()]);
        }
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
