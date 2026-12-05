import tkinter as tk

root = tk.Tk()                          # the window
root.title("Test")
label = tk.Label(root, text="0", font=("Arial", 72))
label.pack()                            # put the label in the window

count = 0

def update():
    global count
    count += 1
    label.config(text=str(count))       # change the text shown
    root.after(500, update)             # run update again in 500 ms

update()
root.mainloop()                         # hand control to the window