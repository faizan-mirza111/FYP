import React from "react";
import { Link } from "react-router-dom";
import { Button } from "./Button";
import "./Footer.css";
import logo from "../images/myLogo.png";

function Footer() {
  return (
    <div className="footer-container">
      {/* Removed the footer-subscription section as requested */}
      {/* <section className="footer-subscription">
        <p className="footer-subscription-heading">
          Get the most LIVELY videos with one click
        </p>
        <p className="footer-subscription-text">You can start at any time.</p>
      </section> */}
      <section className="social-media">
        <div className="social-media-wrap">
          <div className="footer-logo">
            <Link to="/" className="social-logo">
              FoleyGen
              <img src={logo} alt="logo" width={40} height={40}></img>
            </Link>
          </div>
          <small className="website-rights">FoleyGen © 2025</small>
        </div>
      </section>
    </div>
  );
}

export default Footer;
