# Same Spots: sponsor the rescue animal that looks like yours

**In one line:** add a photo of your cat or dog, meet its look-alikes in rescue, help one from RM 15, and share the picture of the pair.

**[Try it](https://valginer0.github.io/same-spots/)** · [Video](https://youtu.be/zmLTWkoIVLI) · [Code](https://github.com/valginer0/same-spots)

## The problem

Appeals mostly ask them to care about an animal they have never met, and a page of hundreds of waiting animals gives no reason to stop at any one of them.

Same Spots starts from the animal the visitor already loves. "This one looks just like Milo" is a reason to stop, and a reason to tell somebody.

It is aimed at pet owners who are not adopting. They already have a pet, and many have no room for another.

## How it works

1. The owner chooses a photo of their pet, or tries one of ours.
2. The page shows three look-alikes who still need sponsors.
3. The owner helps one with RM 15 once, or RM 45 every three months. This is a contest entry, not an official PetFinder.my service: no money moves, and the animals' names, needs and sponsor counts are invented.
4. They get a picture of the pair, "Same spots", to share or save.

A second tab lets rescuers check that an appeal's photo is not borrowed from another listing.

## The model, and how we tested it

DINOv2-small, a free image model from Meta (Apache 2.0), turns each photo into 384 numbers. Similar animals get similar numbers. We use it as published, in a compressed 23 MB version that runs in the visitor's own browser. All results below are on the contest's own photos: 3,000 animals listed singly, 72% of them mixed breed or plain domestic cats.

**Look-alikes.** We take each animal's nearest neighbour from a *different* rescuer, so photos from the same home cannot help.

| Method | Same species | Same main colour, as the rescuer wrote it |
|---|---|---|
| Chance | 50.5% | 27.5% |
| Matching by colour, given the species | 100% | 36.8% |
| Same Spots | **99.5%** | **54.1%** (±1.8) |

**A test with a known answer.** Given a second photo of an animal, can we find the first among 3,000? Same Spots ranks it first **50.7%** of the time (±1.8). Matching by colour manages 13.3%, and chance 0.03%. Part of this is easy, because both photos are often taken in the same place.

**Telling pets from other photos.** Our first version looked perfect on rescue photos, then refused 8.9% of owners' photos from a public set (Oxford-IIIT Pet, mostly pedigree animals). We added 500 of those to its training. On 1,500 others it now refuses 0.07%. It lets in 0.13% of photos that show no pet, though wild cats still fool it 18% of the time.

## Fair to the plain ones

Look-alike matching has a catch: common-looking favourites collect gifts while others get nothing. So among animals that are *nearly* as alike, we show the one with the fewest sponsors first, and never one that already has all it needs.

We simulated it with 500 listed animals, each with room for four sponsors:

| | Always the nearest | Nearest with room left | Our rule |
|---|---|---|---|
| No sponsor, after 500 gifts | 50.4% | 48.4% | **31.8%** |
| No sponsor, after 1,500 gifts | 28.5% | 11.7% | **4.5%** |
| Gifts beyond what was needed, after 1,500 | 33.1% | 0% | **0%** |
| Match has the same main colour, after 1,500 | 52.3% | 51.8% | 52.0% |

The middle column only hides animals that are full. The rest of the gain comes from our rule. The cost in likeness is small. These are simulated visitors who always help the first animal they see; real ones will not.

Between equals, a small nudge goes to animals a model expects to wait longest. That model is weak (AUC 0.688 on rescuers it had never seen; age alone gives 0.606), and the nudge changed little.

## Catching borrowed photos

We altered 150 listed photos in six ways the check was built for: squeezed, cropped, mirrored, recoloured, bordered, and cropped and mirrored. It caught all 900.

That test flatters it, so we tried six edits it was not built for:

| Edit | Caught |
|---|---|
| Turned 8 degrees | 99.3% |
| Text banner added | 98.7% |
| Off-centre crop, mirrored | 93.3% |
| Tight crop, 60% kept | 88.7% |
| Phone screenshot | 88.0% |
| Corner crop, 70% kept | **67.3%** |

It also flagged 3 of 465 honest photos, against 1,000 listed; a longer list would raise more false alarms. An ordinary picture fingerprint caught no mirrored copies and 0.7% of cropped ones. A match holds the appeal until a person looks at it; it never accuses anyone. A photo taken from another website would get past it.

## What it costs to run

**No server for the AI.** The matching runs on the visitor's own device and the photo is never uploaded, so this demonstration is only files. A first visit is about 29 MB, which the browser can keep.

| Per 1,000 users | |
|---|---|
| Hosting | RM 0 |
| AI | RM 0 |
| Expected gifts, after fees | RM 74 to 148 |

GitHub Pages hosts this demonstration within its 100 GB monthly limit, about 3,400 first visits. For PetFinder's traffic, Cloudflare Pages serves static files free without a request limit [1], and our files fit its 25 MiB limit [2].

**Who pays, and what is simulated.** Pet owners pay. The money would go through PetFinder's own payment account to the vet, shop or rescuer. Payment, sponsor counts and animals' needs are simulated here; the real ones need PetFinder's existing site. Fake visits gain nothing, because only a completed payment would count as a sponsor.

**Payment fees matter more than hosting.** On a RM 15 gift, using one Malaysian provider's published rates [3] plus 8% tax:

| Way of paying | Fee | Share of RM 15 |
|---|---|---|
| DuitNow QR | RM 0.24 | 1.6% |
| FPX bank transfer | RM 1.35 | 9.0% |
| Automatic card payment | RM 1.72 | 11.5% |

That is why the page suggests one gift, or RM 45 every three months, and not RM 15 a month. At RM 45 the automatic card fee falls to 5.5%.

## What it might raise

We do not know, and we would rather show the sum than a big number. About 1% of visitors to charity websites give or subscribe, according to an industry benchmark mostly covering larger, Western charities [4]. If a half to all of that held here, 1,000 visits would bring 5 to 10 gifts, or RM 74 to 148 by DuitNow QR. PetFinder's own audience is the reason this could be worth doing: it already has the visitors.

What the research supports, and what it does not:
- One named animal moves people more than a nameless group. In one study, 26% signed a real petition after reading about one named calf, against 13% for several unnamed ones [5].
- Looks matter to people choosing a pet. In five US shelters, 27% of dog adopters named appearance as their most important reason [6].
- **We found no study on whether resemblance to your own pet makes you give.** That is the bet, and it is testable: show half of visitors look-alikes and half a random choice. To tell 0.5% from 0.75% giving takes about 15,600 visits in each half.

## A pilot with PetFinder

1. **Test the bet.** Half of visitors see look-alikes, half a random choice; count the gifts. If look-alikes do not win, keep the photo check and drop the rest.
2. **Real listings.** A nightly job adds new animals' numbers to the file the page reads: about 1 KB each. The photo check against the whole archive belongs on PetFinder's side.
3. **Real money.** PetFinder's payment account, and a receipt shown to the sponsor.

## Limits

- The "owners' pets" in the matching tests are rescue photos too.
- It sees overall look better than exact markings. A rare coat may get a poor match when few animals are listed.
- Tested in Chromium, Firefox and WebKit (Safari's engine) on a computer, and at phone size in Chromium, but not on real phones.

*Rescue photos and listings: PetFinder.my. Sample owners' photos: Oxford-IIIT Pet Dataset, CC BY-SA 4.0. Non-pet training photos: Caltech 101, CC BY 4.0. Built with Claude, an AI coding assistant.*

**Sources**
1. developers.cloudflare.com/pages/functions/pricing
2. developers.cloudflare.com/pages/platform/limits
3. Billplz Basic rates as listed by its competitor HitPay, checked 5 December 2026: hitpayapp.com/my/hitpay-vs-billplz
4. M+R Benchmarks, as quoted by Fundraise Up: fundraiseup.com/blog/average-conversion-nonprofit
5. Summary by Faunalytics: faunalytics.org/does-the-identifiable-victim-effect-extend-to-animals
6. Weiss and others, 2012: pmc.ncbi.nlm.nih.gov/articles/PMC4494324
