// main.go

package main

import (
    "encoding/json"
    "fmt"
    "log"
    "net/http"
    "strconv"
    "time"
    "github.com/gorilla/mux"
    "github.com/dgrijalva/jwt-go"
    "yourapp/models"
    "yourapp/repository"
    "yourapp/utils"
)

// Token secret key (should be kept secret)
var jwtKey = []byte("mysecretkey")

// User represents a user in the system
type User struct {
    ID    string `json:"id"`
    Name  string `json:"name"`
    Email string `json:"email"`
}

// Claims struct for JWT token
type Claims struct {
    Username string `json:"username"`
    jwt.StandardClaims
}

// Middleware for verifying JWT token
func TokenValidationMiddleware(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        tokenString := r.Header.Get("Authorization")
        if tokenString == "" {
            http.Error(w, "Token is required", http.StatusUnauthorized)
            return
        }

        claims := &Claims{}
        token, err := jwt.ParseWithClaims(tokenString, claims, func(token *jwt.Token) (interface{}, error) {
            return jwtKey, nil
        })

        if err != nil || !token.Valid {
            http.Error(w, "Invalid token", http.StatusUnauthorized)
            return
        }

        next.ServeHTTP(w, r)
    })
}

// GenerateJWT generates a JWT token for the user
func GenerateJWT(username string) (string, error) {
    expirationTime := time.Now().Add(24 * time.Hour)
    claims := &Claims{
        Username: username,
        StandardClaims: jwt.StandardClaims{
            ExpiresAt: time.Now().Add(24 * time.Hour).Unix(),
        },
    }
    token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
    return token.SignedString(jwtKey)
}

// GetUserInfo retrieves user information based on userID
func GetUserInfo(w http.ResponseWriter, r *http.Request) {
    vars := mux.Vars(r)
    userID := vars["userID"]

    // Fetch user info from repository (mock database)
    user, err := repository.GetUserByID(userID)
    if err != nil {
        http.Error(w, fmt.Sprintf("Failed to retrieve user: %v", err), http.StatusInternalServerError)
        return
    }

    // Return user info in JSON format
    w.Header().Set("Content-Type", "application/json")
    json.NewEncoder(w).Encode(user)
}

// CreateUser handles user creation requests
func CreateUser(w http.ResponseWriter, r *http.Request) {
    var newUser models.User

    // Decode the request body
    if err := json.NewDecoder(r.Body).Decode(&newUser); err != nil {
        http.Error(w, "Invalid input", http.StatusBadRequest)
        return
    }

    // Save the new user to the mock repository
    userID := strconv.Itoa(time.Now().Nanosecond()) // Generate a mock userID
    newUser.ID = userID
    err := repository.CreateUser(newUser)
    if err != nil {
        http.Error(w, fmt.Sprintf("Failed to create user: %v", err), http.StatusInternalServerError)
        return
    }

    // Respond with the created user
    w.Header().Set("Content-Type", "application/json")
    w.WriteHeader(http.StatusCreated)
    json.NewEncoder(w).Encode(newUser)
}

// Swagger documentation for GetUserInfo API
// @Summary Get user information
// @Description Retrieve detailed information of a user by their userID.
// @Accept  json
// @Produce  json
// @Param userID path string true "User ID"
// @Success 200 {object} models.User "User Information"
// @Failure 400 {string} string "Invalid user ID"
// @Failure 500 {string} string "Failed to retrieve user information"
// @Router /user/{userID} [get]
func main() {
    r := mux.NewRouter()

    // JWT token validation for protected routes
    r.Use(TokenValidationMiddleware)

    // Public routes
    r.HandleFunc("/auth/login", Login).Methods("POST")
    r.HandleFunc("/user", CreateUser).Methods("POST")

    // Protected routes
    r.HandleFunc("/user/{userID}", GetUserInfo).Methods("GET")

    // Start the server
    log.Fatal(http.ListenAndServe(":8080", r))
}

// Login generates a JWT token for authenticated users
func Login(w http.ResponseWriter, r *http.Request) {
    var credentials models.LoginCredentials

    // Decode the login credentials
    if err := json.NewDecoder(r.Body).Decode(&credentials); err != nil {
        http.Error(w, "Invalid credentials", http.StatusBadRequest)
        return
    }

    // Here, you would validate credentials (e.g., check against a database)
    // For simplicity, we just assume successful login for any credentials
    token, err := GenerateJWT(credentials.Username)
    if err != nil {
        http.Error(w, fmt.Sprintf("Failed to generate token: %v", err), http.StatusInternalServerError)
        return
    }

    // Respond with the JWT token
    w.Header().Set("Content-Type", "application/json")
    json.NewEncoder(w).Encode(map[string]string{"token": token})
}
