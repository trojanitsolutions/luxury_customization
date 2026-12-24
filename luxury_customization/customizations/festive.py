import frappe

LOGIN_COOKIE = "festive_login"


def flag_new_login(login_manager=None):
	"""Tell the desk that the user has just logged in. `public/js/festive.bundle.js` reads and clears the cookie."""
	frappe.local.cookie_manager.set_cookie(LOGIN_COOKIE, "1")
