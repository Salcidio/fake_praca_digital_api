# Courier Vehicle Photo Upload API

## Overview
The **Courier Vehicle Photo Upload** endpoint allows a courier to upload front and back images of their vehicle. The images are processed, stored, and the URLs are saved in the courier's profile.

## HTTP Request
- **Method:** `POST`
- **URL:** `/api/v1/users/{courier_id}/vehicle/photos`
- **Path Parameter:**
  - `courier_id` – `string` – Unique identifier of the courier (typically the user ID).
- **Headers:**
  - `Authorization: Bearer <JWT_TOKEN>` – *Required* (placeholder for your auth scheme).
- **Content-Type:** `multipart/form-data`
- **Form Data Parameters:**
  - `front` – `file` – Image of the vehicle front side.
  - `back` – `file` – Image of the vehicle back side.

## Request Example (cURL)
```bash
curl -X POST "https://api.example.com/api/v1/users/12345/vehicle/photos" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "front=@/path/to/front.jpg" \
  -F "back=@/path/to/back.jpg"
```

## Response
- **Status:** `200 OK`
- **Content-Type:** `application/json`
- **Body:** Returns the updated courier profile (the same shape as `CourierProfileResponse`). The relevant part is the `documents` field containing the image URLs.

### Example Response JSON
```json
{
  "user_id": "12345",
  "license_number": "ABC1234",
  "vehicle_type": "motorcycle",
  "documents": {
    "vehicle_front": "https://storage.example.com/courier_12345_vehicle_front_1716374312.jpg",
    "vehicle_back": "https://storage.example.com/courier_12345_vehicle_back_1716374312.jpg"
  },
  "is_online": true,
  "created_at": "2024-05-01T10:20:30Z",
  "updated_at": "2024-05-21T14:35:10Z"
}
```

## Errors
| HTTP Code | Condition | Description |
|-----------|-----------|-------------|
| `400` | Invalid image format or processing error | Returns a message describing the validation issue. |
| `404` | Courier profile not found | The `courier_id` does not correspond to an existing profile. |
| `500` | Storage service failure | Unable to upload one or both images. |

## Notes
- Images are optimized by `process_image` before upload.
- Filenames are generated uniquely using a timestamp.
- The storage service returns a public URL used in the profile `documents` field.

# Courier Vehicle Photo Upload API

## Overview
The **Courier Vehicle Photo Upload** endpoint allows a courier to upload front and back images of their vehicle. The images are processed, stored, and the URLs are saved in the courier's profile.

## HTTP Request
- **Method:** `POST`
- **URL:** `/api/v1/users/{courier_id}/vehicle/photos`
- **Path Parameter:**
  - `courier_id` – `string` – Unique identifier of the courier (typically the user ID).
- **Headers:**
  - `Authorization: Bearer <JWT_TOKEN>` – *Required* (placeholder for your auth scheme).
- **Content-Type:** `multipart/form-data`
- **Form Data Parameters:**
  - `front` – `file` – Image of the vehicle front side.
  - `back` – `file` – Image of the vehicle back side.

## Request Example (cURL)
```bash
curl -X POST "https://api.example.com/api/v1/users/12345/vehicle/photos" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "front=@/path/to/front.jpg" \
  -F "back=@/path/to/back.jpg"
```

## Response
- **Status:** `200 OK`
- **Content-Type:** `application/json`
- **Body:** Returns the updated courier profile (the same shape as `CourierProfileResponse`). The relevant part is the `documents` field containing the image URLs.

### Example Response JSON
```json
{
  "user_id": "12345",
  "license_number": "ABC1234",
  "vehicle_type": "motorcycle",
  "documents": {
    "vehicle_front": "https://storage.example.com/courier_12345_vehicle_front_1716374312.jpg",
    "vehicle_back": "https://storage.example.com/courier_12345_vehicle_back_1716374312.jpg"
  },
  "is_online": true,
  "created_at": "2024-05-01T10:20:30Z",
  "updated_at": "2024-05-21T14:35:10Z"
}
```

## Errors
| HTTP Code | Condition | Description |
|-----------|-----------|-------------|
| `400` | Invalid image format or processing error | Returns a message describing the validation issue. |
| `404` | Courier profile not found | The `courier_id` does not correspond to an existing profile. |
| `500` | Storage service failure | Unable to upload one or both images. |

## Notes
- Images are optimized by `process_image` before upload.
- Filenames are generated uniquely using a timestamp.
- The storage service returns a public URL used in the profile `documents` field.

---
## Create Courier Profile

- **Method:** `POST`
- **URL:** `/api/v1/users/profile`
- **Headers:** `Authorization: Bearer <JWT_TOKEN>` (required)
- **Request Body (JSON):**
  ```json
  {
    "license_number": "string",
    "vehicle_type": "string"
    // optional document URLs can be added later via the vehicle photos endpoint
  }
  ```
- **Response:** Returns the created `CourierProfileResponse` object, same schema as profile retrieval.

### Example Request (cURL)
```bash
curl -X POST "https://api.example.com/api/v1/users/profile" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"license_number":"ABC1234","vehicle_type":"motorcycle"}'
```

### Example Response (JSON)
```json
{
  "user_id": "12345",
  "license_number": "ABC1234",
  "vehicle_type": "motorcycle",
  "documents": {},
  "is_online": false,
  "created_at": "2024-05-01T10:20:30Z",
  "updated_at": "2024-05-01T10:20:30Z"
}
```

*Generated based on `modules/users/courier_controller.py`.*
*Generated based on `modules/users/courier_controller.py`.*
