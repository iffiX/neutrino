// Package jsonscan reads a JSON text in place. It names values by their byte
// range and copies none of them, so a body of many megabytes costs one pass.
package jsonscan
