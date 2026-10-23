import smtplib

print("STARTING")

server = smtplib.SMTP("smtp.gmail.com", 587, timeout=10)
print("CONNECTED")

server.starttls()
print("TLS DONE")

server.login("elizigrace1@gmail.com", "ksckjvbwubjdcvel")
print("LOGGED IN")

server.sendmail(
    "elizigrace1@gmail.com",
    "elizigrace1@gmail.com",
    "Subject: Test\n\nWorking"
)

print("SENT")

server.quit()
print("DONE")


