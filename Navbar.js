import React, { useState, useEffect, useContext } from "react";
import { Link, useNavigate } from "react-router-dom";
import "./Navbar.css";
import { Button } from "./Button";
import logo from "../images/myLogo.png";
import { AuthContext } from "../contexts/AuthContext";

function Navbar() {
  const [click, setClick] = useState(false);
  const handleClick = () => setClick(!click);
  const closeMobileMenu = () => setClick(false);
  const [button, setButton] = useState(true);
  const { currentUser, logout } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleLogout = async () => {
    try {
      await logout();
      navigate('/');
    } catch (error) {
      console.error('Failed to log out:', error);
    }
  };

  //For Showing menu bar when window size is shrinked
  const showButton = () => {
    if (window.innerWidth <= 960) {
      setButton(false);
    } else {
      setButton(true);
    }
  };

  //For Removing signup button after resfresh
  useEffect(() => {
    showButton();
  }, []);

  // calls showButton() when window is resized
  window.addEventListener("resize", showButton);

  return (
    <>
      <nav className="navBar">
        <div className="navbar-container">
          <Link to="/" className="navbar-logo" onClick={closeMobileMenu}>
            FoleyGen
            <img src={logo} alt="logo" width={40} height={40}></img>
          </Link>

          <div className="menu-icon" onClick={handleClick}>
            {/* turns bar menu to cross when clicked */}
            <i className={click ? "fas fa-times" : "fas fa-bars"}></i>
          </div>
          {/* appear and disappearing of menu */}
          <ul className={click ? "nav-menu active" : "nav-menu"}>
            <li className="nav-item">
              <Link to="/" className="nav-links" onClick={closeMobileMenu}>
                Home
              </Link>
            </li>
            <li className="nav-item">
              <Link to="/about" className="nav-links" onClick={closeMobileMenu}>
                About
              </Link>
            </li>
            <li className="nav-item">
              <Link to="/edit" className="nav-links" onClick={closeMobileMenu}>
                Edit Now
              </Link>
            </li>
            {currentUser ? (
              <li className="nav-item">
                <Button buttonStyle="btn--outline" onClick={handleLogout} style={{ fontWeight: 700 }}>
                  Logout
                </Button>
              </li>
            ) : (
              <>
                <li className="nav-item">
                  <Link to="/login" className="nav-links" onClick={closeMobileMenu}>
                    Login
                  </Link>
                </li>
                <li className="nav-item">
                  <Link to="/signup" className="nav-links" onClick={closeMobileMenu}>
                    Sign Up
                  </Link>
                </li>
              </>
            )}
          </ul>
        </div>
      </nav>
    </>
  );
}

export default Navbar;
