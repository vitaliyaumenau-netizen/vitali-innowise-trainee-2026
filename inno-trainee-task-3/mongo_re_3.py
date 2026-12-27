average_rating_for_each_day = [
    {
        '$group': {
            '_id': '$at', 
            'averageRating': {
                '$avg': '$score'
            }
        }
    }
]