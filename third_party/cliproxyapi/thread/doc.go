// Package thread decides which part of a Claude Messages request goes to the
// vendor. It reads a request of the tool, compares it with the answers kept
// before by digest alone, and builds the body of a message thread's create or
// continue request. It reads an answer's stream for the digest the next
// request is compared with. It sends nothing and stores no text.
package thread
