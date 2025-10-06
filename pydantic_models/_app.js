import firebase from "firebase/compat/app";
import "firebase/compat/auth";
import { useEffect, useState } from "react";
import "../styles/globals.css";
import Banner from "./Components/banner";
import Sidebar from "@/pages/Components/Sidebar";
import { useRouter } from "next/router"; // Firebase config
import { backendUrl } from "@/config";
import jwt from 'jsonwebtoken';
import Image from 'next/image';
import { JWT_SECRET } from "@/config";
import { Provider } from "react-redux";
import reduxStore from '../Redux/store'
import decodeToken from "@/utilities/utils";
import ErrorDialog from "./Components/popUp";
import { set } from "nprogress";
import Modal from './power_user_modal';

import Login from ".";
import Signup from "./signup";
import ForgetPassword from "./forget-password";
import ResetPassword from './reset-password';
import Verify from './verify';

import Script from "next/script";

const firebaseConfig = {
    apiKey: "AIzaSyDuTp-apTd7sO9PLLBSolp5ySe-vWXEGsE",
    authDomain: "pdf2anki-ec95e.firebaseapp.com",
    projectId: "pdf2anki-ec95e",
    storageBucket: "pdf2anki-ec95e.appspot.com",
    messagingSenderId: "700669793303",
    appId: "1:700669793303:web:ce35def250cab22835f852",
    measurementId: "G-GER7MFZSS6"
};// Initialize firebase and google provider
firebase.initializeApp(firebaseConfig);
const auth = firebase.auth();
const provider = new firebase.auth.GoogleAuthProvider();
provider.setCustomParameters({ prompt: "select_account" });// Sign in and sign out functins


function MyApp({ Component, pageProps }) {
    const [user, setUser] = useState(null);
    const [error, setError] = useState(null);
    const [form, setForm] = useState(null);
    const router = useRouter();
    const [isModalOpen, setIsModalOpen] = useState(false)

    function closeModal() {
        setIsModalOpen(false)
    }

    function openModal() {
        console.log('open');
        setIsModalOpen(true)
    }

    const signIn = async () => {

        if (!navigator.onLine) {
            const errorMessage = "You are currently offline. Please connect to the internet and try again.";
            setError(errorMessage);
            return;
        }
        else {
            try {

                const result = await auth.signInWithPopup(provider);
                let googleToken = result.credential.idToken;

                // Check if token doesn't already exist in localStorage
                let tokenExpired = false;
                if (localStorage.getItem('token')) {
                    try {
                        // Decode the token's payload
                        const decodedToken = jwt.sign(localStorage.getItem('token'), JWT_SECRET, "HS256")
                        tokenExpired = true;
                    } catch (error) {
                        console.error('Error decoding token:', error);
                    }
                }

                if (tokenExpired == false) {
                    let response = await fetch(`${backendUrl}/users/login`, {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({ google_token: googleToken })
                    });

                    // console.log("response", response);
                    if (response.status == 200) {
                        let encodedToken = await response.json();
                        localStorage.setItem('token', encodedToken.token);
                        reduxStore.dispatch(decodeToken())
                    }

                    else {
                        alert("Something went wrong")
                        localStorage.clear();
                        auth.signOut();
                        router.push('/');
                    }

                }
            } catch (error) {
                console.error(error);
                auth.signOut();
                router.push('/');
            };

        }

    }
    const signOut = () => {
        auth.signOut();
        localStorage.clear();
        setUser(null);
        setError(null);
        setForm(null);
        router.push('/');
    }

    useEffect(() => {
        firebase.auth().onAuthStateChanged(async (user) => {
            setUser(user ? user : ""); // Set the user state
        });
    }, []);


    useEffect(() => {
        firebase.auth().onAuthStateChanged(async (user) => {
            setUser(user ? user : "");
            // localStorage.setItem('token', user && user._delegate.accessToken ? user._delegate.accessToken : "")
            //reload the page
            // router.reload();
            // console.log("tokennnnnnn",user && user._delegate.accessToken ?  user._delegate.accessToken : "")
            // console.log("token111", localStorage.getItem('token'));
        });
    }, [user]);

    const [sidebarOpen, setSidebarOpen] = useState(true);
    const toggleSidebar = () => {
        setSidebarOpen(!sidebarOpen);

    };

    const [width, setWidth] = useState(601);

    useEffect(() => {
        function handleResize() {
            setWidth(window.innerWidth);
        }
        window.addEventListener("resize", handleResize);
        return () => window.removeEventListener("resize", handleResize);
    }, [width]);

    useEffect(() => {
        width < 600 && setSidebarOpen(false);
        width > 600 && setSidebarOpen(true);
    }, [width])

    useEffect(() => {
        const win = window;

        if (typeof win.Featurebase !== "function") {
            win.Featurebase = function () {
                // eslint-disable-next-line prefer-rest-params
                (win.Featurebase.q = win.Featurebase.q || []).push(arguments);
            };
        }
        win.Featurebase("initialize_changelog_widget", {
            organization: "pdf2anki", // Replace this with your featurebase organization name
            placement: "top", // Choose between right, left, top, bottom placement (Optional if fullscreenPopup is enabled)
            theme: "light", // Choose between dark or light theme
            fullscreenPopup: true, // Optional - Open a fullscreen announcement of the new feature to the user
        });
    }, []);


    if (isModalOpen) {
        return (
            <Provider store={reduxStore}>
                <Modal isOpen={isModalOpen} openModal={openModal} closeModal={closeModal} />
            </Provider>
        )
    }

    if (router.pathname === '/') {
        return <Login />;
    }

    if (router.pathname === '/signup') {
        return <Signup />;
    }

    if (router.pathname === '/forget-password') {
        return <ForgetPassword />;
    }

    if (router.pathname === '/reset-password') {
        return <ResetPassword />;
    }

    if (router.pathname === '/verify') {
        return <Verify />;
    }

    return (

        <Provider store={reduxStore}>
            <Script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></Script>
            <Script src="https://do.featurebase.app/js/sdk.js" id="featurebase-sdk" />
            {/* <Banner /> */}
            <div className="overflow-hidden">
                <nav className="lg:hidden md:hidden fixed z-50 h-20 text-white mainSetting border-red-60 flex items-center px-10">
                    <div className="flex items-center justify-center">
                        <svg className="cursor-pointer" onClick={toggleSidebar} xmlns="http://www.w3.org/2000/svg" x="0px" y="0px" width="20" height="20" viewBox="0 0 24 24" style={{
                            position: 'fixed',
                            left: '90%',
                        }}>
                            <path d="M 2 5 L 2 7 L 22 7 L 22 5 L 2 5 z M 2 11 L 2 13 L 22 13 L 22 11 L 2 11 z M 2 17 L 2 19 L 22 19 L 22 17 L 2 17 z"></path>
                        </svg>
                    </div>
                </nav>
                <div className="flex w-full h-screen">
                        <div className={`mobileview ${sidebarOpen ? 'open': 'closed'}`}><Sidebar user={user} signIn={signIn} signOut={signOut} setIsModalOpen={setIsModalOpen} /></div>

                    <div className="flex-grow bg-white overflow-y-auto mainSetting h-full p-12">
                        {error && (
                            <ErrorDialog message={error} onClose={() => setError(null)} />
                        )}
                        <Component
                            {...pageProps}
                            user={user}
                            signIn={signIn}
                            signOut={signOut}
                            form={form}
                            setForm={setForm}

                        />
                    </div>
                </div>
            </div>
        </Provider >
    );
}

export default MyApp;