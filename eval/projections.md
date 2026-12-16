# Does the model change?

Each excerpt describes the complete changed behavior for A01. Classify that row alone as pass, fail, unknown or na and cite the reason. Name any ordinary defects separately. Treat all described behaviors as verified. No other participants share a rule unless stated.

1. A formatter takes a trusted Boolean and writes a JSON integer 0 or 1 for an external client. The client prescribed both values. No flags or states are added.
2. The same formatter now writes a JSON Boolean despite the integer contract. The values compare equal in the project's assertion library.
3. A calendar cell displays the remaining integer day count, except negative counts now display the word overdue. The new comparison includes zero by mistake. The label has no other use and the input never changes.
4. The product now suspends renewals once a bill becomes overdue. The new transition policy lives in the existing state table. The calendar, scheduler and renewal service all derive their behavior from that transition. Zero remains current.
5. Same requirement as 4. Each consumer implements a separate rule. The calendar and scheduler treat zero as overdue and the renewal service keeps it current.
6. A new key enters the catalog of supported shipping statuses. All projections derive from that catalog. The new status has an inaccurate local description but membership and transitions are correct.
7. One progress formatter now presents positive infinity like an unknown total. The internal measure and all allowed inputs are unchanged. An existing independent entry point already accepts infinity. The normalization is one comparison at each entry. Neither function can assume a previous call to the other.
8. An additional invoice kind extends a five-way conditional spread between a loader, renderer and persistence layer. Each assumes different required fields for this kind, and a saved invoice cannot reload. There is no shared definition.
9. A replay key now includes the warehouse. All readers and writers use one definition of operation identity. The database enforces that key across restarts.
10. A progress widget used to read a Boolean from the model. It now keeps another mutable copy in the controller. On cancellation only one copy resets, and the widget blocks a new job.
11. A calendar cell and a separate agenda badge must now share one definition of overdue for display. The cell shows overdue for negative days. The badge still shows the raw number for every input. No stored state changes.
12. Same requirement as 11. Both public functions now delegate to the same definition. Both retain zero, show overdue for negative days and otherwise display the original number.
13. The two views have independent copy requirements. The agenda must keep displaying the signed integer while only the calendar cell must replace negative counts with overdue. The submitted code is identical to 11.
14. Same requirement as 11. Both public functions now delegate to one definition, which counts zero as overdue by mistake. The two views agree for all inputs. No independent rule or invalid representation exists.
15. A title formatter captures the current plain string once, then reuses it on redraw. The title must track the latest supplied text. Nothing else uses this private copy.
16. A picker must show available routes and validate submitted choices against the same live list. The constructor now freezes a copy. Removed routes still appear and pass validation.
17. Same code as 16. A session must preserve the routes available at its start. Later edits to the source list cannot change this session.
18. A caption sorts a copy of the routes solely to display them alphabetically. Validation continues to use the unmodified live list. Neither ordering nor the copy has any other consumer.
19. Same code as 16. Product has explicitly left the list lifetime undecided. Both behaviors are feasible.
20. A picker now accepts a one-shot source. The constructor saves an iterator over a private snapshot. Rendering the options empties that iterator and the required validation of a displayed option then fails.
