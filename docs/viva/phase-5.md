# Phase 5 (student reviews)
Student `POST /student/review/add/` bhejta hai → `config/urls.py` ka route
→ `cafes/views_student.py` ka `ReviewSave.post()` → `ReviewInputForm` data validate karta hai
→ ORM `update_or_create()` se student ki review banti ya update hoti hai
→ cafeteria page par redirect hota hai.

`MyReviews` sirf logged-in student ki reviews dikhata hai.
Rating 1 se 5 tak star picker se select hoti hai; comment 500 characters tak hota hai.
Delete request `item_id` aur current user dono se filter hoti hai.

Q: Duplicate review kyun nahi banti? A: Har meal aur student ka unique pair hai.
Q: Kya student doosre ki review delete kar sakta hai? A: Nahin, query current user se bhi filter hoti hai.
