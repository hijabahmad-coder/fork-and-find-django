# Phase 5 (student reviews)
Student browser `/student/reviews/` kholta hai → `config/urls.py` URL ko `MyReviews` se map karta hai.
`RoleRequiredMixin` guest aur non-student ko rokta hai → `Review` ORM query current user ke reviews lati hai.
`templates/student/my_reviews.html` cards render karta hai → response browser ko milta hai.
Review POST `/student/review/add/` → `ReviewSave` → `ReviewSaveForm` validation → `update_or_create`
current student ki review update karta hai → cafeteria URL par redirect hota hai.

Rating star picker se select hoti hai; comment ke saath live 500-character counter hai.
PHP: `student/my_reviews.php`, `review_form.php`, `review_add.php`, `review_delete.php` replace hue.
Farq: Django Form, ORM aur role guard use hue; `user_id` POST se nahi liya.

Q: `update_or_create` ka faida? A: Ek student-item pair par nayi duplicate row banne ke bajaye purani row update hoti hai.
Q: Doosre student ki review delete kyun nahi hoti? A: Query `item` ke saath `request.user` bhi filter karti hai.
