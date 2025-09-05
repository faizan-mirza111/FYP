import React, { useState } from 'react';
import { sendPasswordResetEmail } from 'firebase/auth';
import { auth } from '../../firebase';
import { Link } from 'react-router-dom';
import './AuthForm.css';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage('');
    setError('');
    try {
      await sendPasswordResetEmail(auth, email);
      setMessage('Password reset email sent! Please check your inbox.');
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="auth-form-container">
      <form className="auth-form-card" onSubmit={handleSubmit}>
        <div className="auth-form-title-row">
          <span className="auth-form-title">Reset Password</span>
          <Link to="/login" className="auth-form-link">Log In</Link>
        </div>
        {message && <div className="auth-form-error" style={{background:'#e6ffed', color:'#15803d'}}>{message}</div>}
        {error && <div className="auth-form-error">{error}</div>}
        <label className="auth-form-label" htmlFor="email">Enter your email</label>
        <input
          id="email"
          className="auth-form-input"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <button className="auth-form-btn" type="submit">Send Reset Email</button>
      </form>
    </div>
  );
} 