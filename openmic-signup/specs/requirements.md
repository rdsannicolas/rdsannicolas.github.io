# Requirements: OpenMic Signup

Status: Approved

How to use this file: answer the questions in Part 1 in your own words. Rough notes are fine, and "not sure" is a fine answer. Then ask Claude to turn your answers into Part 2. This file is public, so leave out real emails and names.

## Part 1: Your answers

### The basics

**What problem does this solve? How do signups work today?**
Today, people have to appear at the venue in person, wait in line, then pick a rock from a bag. The rock dicates your place in the queue to play.
By using this web application, we will remove the dependency of showing up in person and waiting in line.  The first person to access the site will chose their place in line to play.
- 

**How will you know it's working well?**
We know it's working well when the host receives a full list of musicians by email at 6:30pm on Thursday.

- 

### Venues and events

**Is this for one open mic or several? If several, who adds them?**
This is for one open mic.

- 

**Does each event repeat (such as every Tuesday), or is each date set up separately?**
The open mic repeats every Thursday night.

- 

**What should the page show about an event (place, date, start time, rules)?**
The page should show that the Open Mic is at Kimball's Coffeehouse in Gig Harbor, it happens every Thurday evening, your guitar must be in tune and ready to go, and you have a two song limit, or a 10 minute limit.

- 

### Musicians signing up

**What should musicians enter? Which items are required?**
The musicians should enter a unique email address.

- 

**Do they pick a time slot, join a list in order, or something else?**
Musicians are able to pick the time slot, or an avaialble time slot.
If the musician is appearing at the venue for the first time, there is a note that they should see the host to manually pick when they would like to perform.
- 

**Is there a limit on performers? What happens when it's full (closed, or a waitlist)?**
There are 15 slots, with an additional 5 slots if time permits. For the additional 5 slots, you can only play one song.
When the first 15 slots are full, you have the 5 additional slots. When thos slots are full, they are welcome to appear at the venue to see if there might be enough time to play.

- 

**When do signups open and close?**
Signup starts on Thursday at 5PM, and closes at 6:30PM.
- 

**Can musicians cancel or change a signup? How?**
Musicians can cancel but going back to the website, select the slot they picked, and the click the cancel button.
Musicians cannot change their spot.
- 

**Do musicians get a confirmation? Can they see who else signed up?**
Musicians will get a confirmation by email. Only the host will see who is signed up when they receive the list at 6:30pm.

- 

### The host

**When should the host get the list (a set time before the show, after each signup, on request)?**
The list must be emailed to the host on Thursday at 6:30pm.  The open mic will start at 6:45pm.
- 

**What should the email include, and in what order?**
The email should include the name of the venue, the address, and their place in line.
- 

**Should the host get an email if nobody signs up?**
Yes, in the rare case the nobody signs up, an email appears at 6:30pm, then the host can decide the next steps.

- 

**Can the host change the list, such as removing someone or changing the order?**
No, the emailed list is not changable. But, the host can "pencil" in a person anywhere in the list at their discretion after the 6:30pm email has been received.
- 

### Limits

**How should fake or duplicate signups be handled?**
The musicians must have a unique email address.
- 

**How long should musicians' details be kept after the event?**
The details will be kept in a csv file for 5 years. The details should only include the musicians full name, email address, and their place in line.
- 

**What is your monthly budget for running this?**
The monthly budget should not be more than $40 dollars.
- 

**Anything else it must do, such as work well on phones?**
The web app should be designed for mobile phones first, then a normal web page.
- 

## Part 2: Requirements

Drafted by Claude from the answers in Part 1 and the decisions listed at the end. All times are Pacific Time.

### 1. See the event details

As a musician, I want to see the event details and rules so that I know what to expect.

- 1.1 The system shall show the venue (Kimball's Coffeehouse in Gig Harbor), that the open mic is every Thursday evening, and the 6:45 PM start time.
- 1.2 The system shall show the rules: your guitar must be in tune and ready to go, and you have a limit of two songs or 10 minutes.
- 1.3 The system shall show a note asking first-time performers to see the host at the venue to choose when to perform. The note shall not stop anyone from signing up online.

### 2. Signup hours

As a host, I want signups open only at set times so that everyone has the same chance at a slot.

- 2.1 When it is 5:00 PM on Thursday, the system shall open signups with every slot available.
- 2.2 When it is 6:30 PM on Thursday, the system shall close signups and cancellations.
- 2.3 While signups are closed, the system shall show when they next open and shall not accept signups or cancellations.
- 2.4 The system shall let the site owner mark a Thursday as having no open mic.
- 2.5 While a Thursday is marked as having no open mic, the system shall say so on the page, take no signups for that date, and not email the host a list.

### 3. Pick a slot

As a musician, I want to pick my place in line online so that I don't have to wait in line at the venue.

- 3.1 While signups are open, the system shall show which slots are available and which are taken, without showing who took them.
- 3.2 The system shall offer 15 regular slots, shown as places in line (1 to 15) without clock times.
- 3.3 When a musician submits their full name, a valid email address and an available slot, the system shall reserve that slot for them.
- 3.4 If the name or email is missing or invalid, then the system shall say what to fix and keep what they typed.
- 3.5 If the email address already has a slot for that Thursday, then the system shall refuse the second signup and say why.
- 3.6 If two musicians choose the same slot at nearly the same time, then the system shall give it to the first one received and ask the other to pick again.
- 3.7 The system shall not let a musician change their slot.

### 4. Extra slots

As a musician, I want a chance to play when the regular slots are full so that I don't miss out.

- 4.1 When all 15 regular slots are taken, the system shall offer 5 extra slots (16 to 20).
- 4.2 The system shall say that extra slots are for one song only, and only if time permits.
- 4.3 When all 20 slots are taken, the system shall say that signups are full and that musicians are welcome to come to the venue in case there is time to play.
- 4.4 If a regular slot is cancelled after the extra slots open, then the system shall make the regular slot available to anyone, keep the extra slots open, and not move anyone automatically.

### 5. Confirmation email

As a musician, I want a confirmation email so that I know my place in line.

- 5.1 When a slot is reserved, the system shall email the musician the venue name, the venue street address, their place in line and a private cancel link.

### 6. Cancel a signup

As a musician, I want to cancel my signup so that someone else can use the slot.

- 6.1 When a musician opens their private cancel link while signups are open, the system shall show the page at their slot with a Cancel button.
- 6.2 When the musician clicks Cancel, the system shall remove their signup and make that slot available again.
- 6.3 The system shall allow a cancellation only through the private link for that signup.
- 6.4 If a cancel link is used after signups close or after the signup was already cancelled, then the system shall say so and change nothing.

### 7. Email the list to the host

As a host, I want the full list by email before the show so that I can run the night.

- 7.1 When signups close at 6:30 PM on Thursday, the system shall email the host the date and every slot in order, with the musician's full name or "open" if nobody took it. Extra slots shall be included only if they were offered.
- 7.2 If nobody signed up, then the system shall still email the host at that time and say so.

### 8. Keep records

As a host, I want past signups kept so that I have a history of who signed up.

- 8.1 When signups close, the system shall save each musician's full name, email address and place in line to a CSV file for that date.
- 8.2 The system shall keep each CSV file for 5 years, then delete it.
- 8.3 The system shall keep the CSV files and the host's email address private, and out of the public site and repo. Only the site owner shall have access to the CSV files.
- 8.4 The system shall show a short note on the signup page saying what details are kept and that they are kept for 5 years.

### 9. Works on phones

As a musician, I want the page to work well on my phone so that I can sign up from anywhere.

- 9.1 The system shall be designed for phone screens first, and shall also work on desktop screens.

### 10. Cost

As the site owner, I want low running costs so that I can keep it going.

- 10.1 The system shall cost no more than $40 a month to run.

## Out of scope

Things this version will not do:

- Support more than one open mic or venue.
- Let musicians change slots (they can cancel and sign up again while signups are open).
- Show musicians who else signed up.
- Let the host edit the list online. The host can pencil people in on the emailed list.
- Run an online waitlist after all 20 slots are taken.
- Verify email addresses to stop fake signups. This can be added later if it becomes a problem.

## Open questions

None right now.

## Decisions

Roland accepted these suggestions on 2026-12-30:

- Q1. Musicians enter their full name and email; both are required. (3.3)
- Q2. Musicians cancel through a private link in their confirmation email. (5.1, 6.1 to 6.4)
- Q3. First-time performers see a note but can still sign up online. (1.3)
- Q4. Slots show a place in line, not a clock time. (3.2)
- Q5. A cancelled regular slot reopens to anyone, and nobody is moved. (4.4)
- Q6. The musician's email has the venue, street address and place in line. The host's email has the date and the numbered list of names. (5.1, 7.1)
- Q7. Only the site owner can access the saved CSV files, and the page says what is kept. (8.3, 8.4)
- Q8. The site owner can mark a Thursday as having no open mic. (2.4, 2.5)
- Q9. A unique email is enough for the first version. (3.5)
