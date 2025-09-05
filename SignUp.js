import React, { useState, useContext } from 'react';
import { AuthContext } from '../../contexts/AuthContext';
import { useNavigate, Link } from 'react-router-dom';
import './AuthForm.css';
import logo from '../../images/AFlogo.png';
import { setPersistence, browserLocalPersistence, browserSessionPersistence } from 'firebase/auth';
import { auth } from '../../firebase';

export default function SignUp() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const { signup } = useContext(AuthContext);
  const navigate = useNavigate();
  const [rememberMe, setRememberMe] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await setPersistence(auth, rememberMe ? browserLocalPersistence : browserSessionPersistence);
      await signup(email, password);
      navigate('/');
    } catch (error) {
      setError(error.message);
    }
  };

  return (
    <>
      <video className="auth-bg-video" src="/videos/video-bg-login.mp4" autoPlay loop muted playsInline />
      <div className="auth-bg-overlay" />
      <div className="auth-form-container">
        <form className="auth-form-card" onSubmit={handleSubmit}>
          <img src={logo} alt="Logo" style={{width: 70, height: 70, margin: '0 auto 18px auto', display: 'block', borderRadius: '16px', boxShadow: '0 2px 12px rgba(0,0,0,0.08)'}} />
          <div className="auth-form-title-row">
            <span className="auth-form-title">Sign Up</span>
            <Link to="/login" className="auth-form-link">Log In</Link>
          </div>
          {error && <div className="auth-form-error">{error}</div>}
          <label className="auth-form-label" htmlFor="email">Email address</label>
          <input
            id="email"
            className="auth-form-input"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <label className="auth-form-label" htmlFor="password">Password</label>
          <div className="auth-form-password-wrapper">
            <input
              id="password"
              className="auth-form-input"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              style={{ paddingRight: '38px' }}
            />
            <button
              type="button"
              className="auth-form-password-toggle"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword ? (
                // Eye-off (hide)
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.94 17.94A10.97 10.97 0 0112 19c-5.52 0-10-7-10-7a21.77 21.77 0 014.22-4.94M3 3l18 18" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.88 9.88A3 3 0 0112 9c1.66 0 3 1.34 3 3 0 .39-.08.76-.22 1.1" /></svg>
              ) : (
                // Eye (show)
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M1.5 12s4-7 10.5-7 10.5 7 10.5 7-4 7-10.5 7S1.5 12 1.5 12z" /><circle cx="12" cy="12" r="3" stroke="currentColor" strokeWidth="2" /></svg>
              )}
            </button>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', marginBottom: 16 }}>
            <input
              type="checkbox"
              id="rememberMe"
              checked={rememberMe}
              onChange={e => setRememberMe(e.target.checked)}
              style={{ marginRight: 8 }}
            />
            <label htmlFor="rememberMe" style={{ fontSize: '1rem', color: '#333', cursor: 'pointer' }}>
              Remember Me
            </label>
          </div>
          <button className="auth-form-btn" type="submit">Sign Up</button>
          <Link to="/forgot-password" className="auth-form-forgot">I forgot my password</Link>
        </form>
      </div>
    </>
  );
} 