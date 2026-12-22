Paste an email into a chatbot and look at what just left your PC: your name, your phone number, maybe someone else's address.

I built CLOAK (Conceals Leaks Of Any Kind) for that. It runs on your own PC and swaps private details for stand-ins before you send a message. Sarah becomes Lujain, a phone number becomes 05XXXX101. When the answer comes back, the real details return.

The hard part was Arabic. Chatbots do not leave a name alone: they attach letters to it, add endings, or write it in English. CLOAK still recognises it, and it picks stand-ins of the same gender so the grammar stays right.

How good is it? On 120 test texts it had never seen, it fully hid 92% of the private details. That also means it missed some: a few names, three car plates, some keys, parts of addresses. The texts were written by an AI model, not taken from real people. So the page shows you exactly what will leave your PC, and you should read it before you send it.

It is plain Python with no dependencies, and the misses are published with the code.
