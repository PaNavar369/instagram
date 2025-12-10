'use strict';
import { initializeApp } from "https://www.gstatic.com/firebasejs/9.22.2/firebase-app.js";
import { getAuth, createUserWithEmailAndPassword, signInWithEmailAndPassword, signOut } from "https://www.gstatic.com/firebasejs/9.22.2/firebase-auth.js";

const firebaseConfig = {
    apiKey: "AIzaSyA9yFNVbvP6r7aOxcimIm29vnETuZ4RZOY",
    authDomain: "instagram-e6323.firebaseapp.com",
    projectId: "instagram-e6323",
    storageBucket: "instagram-e6323.firebasestorage.app",
    messagingSenderId: "786160211002",
    appId: "1:786160211002:web:317936c56d7b57b4079103"
  };
  
window.addEventListener('load', function () {
    const app = initializeApp(firebaseConfig);
    const auth = getAuth(app);
    var token = parseTokenCookie(document.cookie);
        console.log("hello world");
    
        // signup of a new user to firebase

    if(document.getElementById("signup-btn")){
        document.getElementById("signup-btn").addEventListener("click", function() {
            const email = document.getElementById("email").value;
            const password = document.getElementById("password").value;
    
            createUserWithEmailAndPassword(auth, email, password)
            .then((userCredential) => {
                // we have a created user
                const user = userCredential.user;
    
                // get the id token for the user who just logged in and force a redirect to /
                user.getIdToken().then((token) => {
                    //document.cookie = "token=" + token + ";path=/;SameSite=Strict";
                    //document.cookie = `token=${token}; path=/; Secure; SameSite=Lax`;
                   
                document.cookie = `token=${token}; path=/; SameSite=None; Secure; max-age=3600`;
                    window.location = "/";
                });
            })
            .catch((error) => {
                // issue with signup that we will drop to console
                console.log(error.code + error.message);
            });
        });
    }
    else
    {
        console.log("no signup btn");
    }


    if(document.getElementById("login-btn")){
        document.getElementById("login-btn").addEventListener("click", function() {
            const email = document.getElementById("email").value;
            const password = document.getElementById("password").value;
        
            signInWithEmailAndPassword(auth, email, password)
            .then((userCredential) => {
                // we have a signed in user
                console.log("logged in");
                console.log(" Auth successful. User:", userCredential.user)
                
                const user =userCredential.user;
                console.log(user);
               
        
                // get the id token for the user who just logged in and force a redirect to /
                user.getIdToken().then((token) => {
                   // document.cookie = "token=" + token + ";path=/;SameSite=Strict";
                  // document.cookie = `token=${token}; path=/; Secure; SameSite=Lax`;
                 
                 document.cookie = `token=${token}; path=/; SameSite=None; Secure; max-age=3600`;
                    window.location = "/";
                });
            })
            .catch((error) => {
                // issue with signup that we will drop to console
                console.log(error.code + error.message);
            
            });
    
        });
    }
        else{
            console.log("no login button");
        }
    
    // signout from firebase
    if(document.getElementById("sign-out-user")){
        document.getElementById("sign-out-user").addEventListener("click", function() {
            signOut(auth)
            .then((output) => {
                // remove the ID token for the user and force a redirect to /
                //document.cookie = "token=;path=/;SameSite=Strict";
                document.cookie = `token=${token}; path=/; Secure; SameSite=Lax`;
                window.location = "/";
            });
        });
    
    }
    else
    {
        console.log("No signout button")
    }
    
    
    function parseTokenCookie(cookie) {
        const cookies = cookie.split(';');
        console.log(cookies)
        for (let i = 0; i < cookies.length; i++) {
            const pair = cookies[i].trim().split('=');
            console.log(pair)
            if (pair[0] === "token") {
                return pair[1];
            }
        }
        console.log("All cookies:", cookie);
        return "";
    }
    
     token = parseTokenCookie(document.cookie);
    console.log("Token:", token);
    
       
});




    // login of a user to firebase


   
