# Login problems and password reset

## I forgot my password
On the login page click **Forgot password?** and enter your work email. The reset link is valid for 30 minutes. Check the spam folder if the email does not arrive within 5 minutes.

## "Account locked" message
After **5 failed login attempts** the account is locked for 15 minutes. Wait 15 minutes and try again, or ask your company administrator to unlock it in **Settings → Users → Unlock**.

## "Invalid credentials" although the password is correct
- Make sure you log in to the right workspace URL (for example `acme.fixflow.app`).
- If your company uses single sign-on (SSO), use the **Log in with SSO** button instead of the password form.
- Clear browser cookies for fixflow.app and try again.

## SSO login fails
SSO (SAML) is configured by your company administrator. If SSO stopped working for the whole company, the identity provider certificate may have expired. The administrator can upload a new certificate in **Settings → Security → SSO**.
