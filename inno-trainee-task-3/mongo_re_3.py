average_rating_for_each_day = [
    {
        '$set': {
            'atDate': {
                '$dateFromString': {
                    'dateString': '$at', 
                    'format': '%Y-%m-%d %H:%M:%S', 
                    'onError': None, 
                    'onNull': None
                }
            }
        }
    }, {
        '$match': {
            'atDate': {
                '$ne': None
            }
        }
    }, {
        '$group': {
            '_id': {
                '$dateTrunc': {
                    'date': '$atDate', 
                    'unit': 'day', 
                    'timezone': 'UTC'
                }
            }, 
            'averageRating': {
                '$avg': {
                    '$convert': {
                        'input': '$score', 
                        'to': 'double', 
                        'onError': None, 
                        'onNull': None
                    }
                }
            }
        }
    }, {
        '$sort': {
            '_id': 1
        }
    }
]