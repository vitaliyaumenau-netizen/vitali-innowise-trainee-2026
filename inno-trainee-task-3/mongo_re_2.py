entries_where_the_content_field_is_less_than_5_characters_long = [
    {
        '$match': {
            'content': {
                '$type': 'string'
            }
        }
    }, {
        '$match': {
            '$expr': {
                '$lt': [
                    {
                        '$strLenCP': '$content'
                    }, 5
                ]
            }
        }
    }
]