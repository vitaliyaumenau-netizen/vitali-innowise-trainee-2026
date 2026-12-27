top_5_frequently_occurring_comments = [
    {
        '$match': {
            'content': {
                '$type': 'string', 
                '$ne': '-'
            }
        }
    }, {
        '$group': {
            '_id': '$content', 
            'count': {
                '$sum': 1
            }
        }
    }, {
        '$sort': {
            'count': -1
        }
    }, {
        '$limit': 5
    }
]