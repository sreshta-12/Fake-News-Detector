import streamlit as st
import db_utils

def login_required(func):
    """
    Decorator: Ensures the user is logged in, otherwise redirects to login page
    """
    def wrapper(*args, **kwargs):
        if not is_logged_in():
            st.warning("Please log in first.")
            show_login_form()
            return None
        return func(*args, **kwargs)
    return wrapper

def init_auth_state():
    """
    Initialize authentication-related session state
    """
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
        
    if 'username' not in st.session_state:
        st.session_state.username = None
        
    if 'auth_page' not in st.session_state:
        st.session_state.auth_page = 'login'  # Options: 'login', 'register'

def is_logged_in() -> bool:
    """
    Check if the user is logged in

    Returns:
        Whether the user is logged in
    """
    return st.session_state.user_id is not None

def login(username: str, password: str) -> bool:
    """
    Validate user credentials and set session state

    Args:
        username: Username
        password: Password

    Returns:
        Whether login was successful
    """
    user_id = db_utils.verify_user(username, password)
    
    if user_id:
        st.session_state.user_id = user_id
        st.session_state.username = username
        return True
    else:
        return False

def logout():
    """
    Log out user and clear session state
    """
    st.session_state.user_id = None
    st.session_state.username = None
    
    # Clear chat history
    if 'messages' in st.session_state:
        st.session_state.messages = []

def register(username: str, password: str, confirm_password: str) -> tuple[bool, str]:
    """
    Register a new user

    Args:
        username: Username
        password: Password
        confirm_password: Confirm password

    Returns:
        (success flag, error message)
    """
    # Validate user input
    if not username or len(username) < 3:
        return False, "Username must be at least 3 characters long."
        
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long."
        
    if password != confirm_password:
        return False, "Passwords do not match."
    
    # Try to create user
    success = db_utils.create_user(username, password)
    
    if success:
        return True, ""
    else:
        return False, "Username already exists. Please choose a different one."

def show_login_form():
    """
    Display the login form
    """
    st.subheader("Login")
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            if login(username, password):
                st.success("Login successful!")
                st.rerun()  # Rerun the app to update UI
            else:
                st.error("Incorrect username or password.")
    
    # Navigation outside form
    st.markdown("---")
    st.markdown("Don't have an account?")
    
    if st.button("Register New Account"):
        st.session_state.auth_page = 'register'
        st.rerun()

def show_register_form():
    """
    Display the registration form
    """
    st.subheader("Register New Account")
    
    with st.form("register_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")
        submit = st.form_submit_button("Register")
        
        if submit:
            success, error_msg = register(username, password, confirm_password)
            if success:
                st.success("Registration successful! You can now log in.")
                st.session_state.auth_page = 'login'
                st.rerun()
            else:
                st.error(error_msg)
    
    # Navigation outside form
    st.markdown("---")
    st.markdown("Already have an account?")
    
    if st.button("Back to Login"):
        st.session_state.auth_page = 'login'
        st.rerun()

def show_auth_ui():
    """
    Display the authentication UI (login or register)
    """
    init_auth_state()
    
    if is_logged_in():
        return True
    
    # If not logged in, show login or registration form
    if st.session_state.auth_page == 'login':
        show_login_form()
    else:
        show_register_form()
    
    return False
