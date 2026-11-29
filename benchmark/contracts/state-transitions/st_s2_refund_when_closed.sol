// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: Closed has its own refund exit.
contract RefundWhenClosed {
    enum State { Open, Closed }
    State public state;
    address public owner;
    mapping(address => uint256) public balances;
    constructor() { owner = msg.sender; }
    function deposit() external payable { require(state == State.Open); balances[msg.sender] += msg.value; }
    function withdraw() external {
        require(state == State.Open);
        uint256 a = balances[msg.sender];
        balances[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
    function refund() external {
        require(state == State.Closed);
        uint256 a = balances[msg.sender];
        balances[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
    function close() external { require(msg.sender == owner); state = State.Closed; }
}
