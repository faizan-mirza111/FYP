import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';

const firebaseConfig = {
  apiKey: "AIzaSyB_LAobluaOqW5spLZQZxcNtMdNqYYGv5w",
  authDomain: "foley-ai-69d45.firebaseapp.com",
  projectId: "foley-ai-69d45",
  storageBucket: "foley-ai-69d45.firebasestorage.app",
  messagingSenderId: "486821660168",
  appId: "1:486821660168:web:1960daa8488fe6f86a33bd",
  measurementId: "G-TQY5G60R71"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export default app; 