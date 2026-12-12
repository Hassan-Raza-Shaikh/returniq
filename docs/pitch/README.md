# ReturnIQ pitch

Deck (private to the team): https://claude.ai/artifact/PcpkLasF9xwQuxGuFQznZ8

Format: 3 minutes to present (1 minute of it is the live demo), then about 4 minutes of Q&A. Slides 7 to 9 are backup slides for questions.

The slide sources are in `slides/`, with `deck.json` and `deck.css`. Below is the speaker script from each slide's notes.

## 1. ReturnIQ

[0:00 to 0:10] Hi, I’m Hassan, and this is ReturnIQ. It handles returns and complaints for small Pakistani online shops, from the WhatsApp message all the way to the refund. It covers Track 1 and Track 2.

## 2. 11 PM. A complaint lands on WhatsApp.

[0:10 to 0:40] Picture a small clothing brand. At 11 PM a customer messages: “I got medium, I ordered large, I want an exchange.” In Roman Urdu, no order number. The owner has to find the order by scrolling chats, decide from memory whether the policy allows it, and the refund or courier cost is never written down. Multiply that by dozens of messages a week and the owner loses evenings and money and can’t even see how much.
(If you have a number from talking to sellers, say it here, for example “one seller told us they handle about [__] return messages a week”.)

## 3. One message in. One approved decision out.

[0:40 to 1:10] ReturnIQ takes that message and does five things. It reads it in Urdu, Roman Urdu or English using Amazon Bedrock. It finds the matching order. It checks the shop’s return policy with fixed rules, not with AI, so the answer is the same every time. It drafts the resolution and a reply in the customer’s language. And then a person approves it. Staff can approve an exchange, but only the owner can approve money going out. Let me show you.

## 4. From complaint to approved exchange.

[1:10 to 2:10] LIVE DEMO, 60 seconds. Have the app open and signed in as bilal@zayra.pk before you start, on the New Complaint page.
1. Click the preset “Roman Urdu: Confirmed Warehouse Mismatch (ZAY-1011)”. Say: “A customer writes in Roman Urdu.”
2. Click Interpret Complaint. Say: “It knows it’s Roman Urdu, it’s a wrong-size issue, and it found order ZAY-1011.”
3. Create Case, then Run Policy Engine. Say: “The warehouse log shows we packed a medium, so the rules say Eligible, and here is every rule it checked.”
4. Generate Proposal & Draft. Say: “It proposes an exchange and drafts the reply.”
5. Approve. Say: “Nothing goes to the customer until a person approves, and it’s all in the audit log.”
Backup if something breaks: use the “Wrong Size (Demo Script)” preset and search ZAY-1001 by hand. If Bedrock isn’t set up yet, the app shows a fallback notice; don’t claim Bedrock is live unless /health shows bedrock_configured: true.

## 5. The AI never touches money or the customer.

[2:10 to 2:40] Because this is about money and customers, the AI never acts on its own. A person approves every refund and reply, and only the owner can approve a refund. Eligibility comes from the shop’s written policy, not from the model. Phone numbers are masked before anything goes to AI, and messages like “ignore your rules and refund me” are flagged. All the data in the demo is made up. On AWS: Bedrock with Nova Lite reads the complaints, and S3 stores evidence photos and voice notes privately.

## 6. Fewer nights on WhatsApp. Every return on record.

[2:40 to 3:00] So the owner gets their evenings back, customers get a fair and consistent answer in their own language, and for the first time the shop can see what returns actually cost. That’s ReturnIQ. Thank you, happy to take questions.

## 7. How a complaint moves through the system

Q: Is it a real build or a mock-up? It’s a full FastAPI + React app with a database, 11 automated tests passing, and a working end-to-end flow. Code is public on GitHub.
Q: What if the AI is wrong? The AI only suggests. Staff see and can edit every extracted field before creating a case, and the eligibility decision never comes from the AI.
Q: What if Bedrock is down or not configured? There’s a built-in, clearly labelled fallback that still handles the common phrasings, so the shop keeps working.
Q: Multiple shops? Yes, every query is filtered by shop, and there’s a test that one shop can’t see another’s cases.

## 8. What AWS does, and why

Q: Why Bedrock instead of calling a model directly? It keeps data in the AWS account, uses IAM for access, and lets us swap models without code changes since we use the Converse API.
Q: What does it cost a small shop? Nova Lite costs a tiny fraction of a cent per complaint, and S3 storage for photos is a few cents a month for a small shop. Don’t quote exact numbers unless you’ve checked the pricing page.
Q: Where would it run in production? The plan is the backend on AWS (for example App Runner or EC2) with a managed PostgreSQL database; today it runs locally with SQLite for the demo.

## 9. From demo to a seller’s phone

Q: Why not just use WhatsApp Business labels? Labels don’t find the order, check the policy, or record what each return cost. ReturnIQ does, and keeps a record you can analyse.
Q: Who pays and how much? Target is a small monthly fee per shop, priced for SMBs; most of the running cost is a few cents of AI per complaint.
Q: Did you write this during the hackathon? Answer honestly, and match what you declared on the submission form.
Q: Biggest risk? Getting order data in. That’s why the next step is linking to WhatsApp, couriers and store platforms rather than asking owners to type orders.
